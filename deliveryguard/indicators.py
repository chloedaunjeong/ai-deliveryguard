"""The four indicators and the exceptions panel, computed in Python.

This is the reference answer. The SPL searches in splunk/ must give the same
numbers; if they don't, one of them is wrong. Checking that is part of M2.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import config

ORDER = {"green": 0, "amber": 1, "red": 2}


def rag(value: float, rule: dict) -> str:
    if value <= rule["green_max"]:
        return "green"
    if value <= rule["amber_max"]:
        return "amber"
    return "red"


def worst(*colors: str) -> str:
    return max(colors, key=ORDER.get) if colors else "green"


def load_llm_spend(path: Path) -> tuple[float, int]:
    """Sum est_cost_usd from Observatory's llm.jsonl. Missing file -> (0.0, 0)."""
    if not Path(path).exists():
        return 0.0, 0
    total, n = 0.0, 0
    with open(path) as f:
        for line in f:
            if line.strip():
                total += float(json.loads(line)["est_cost_usd"])
                n += 1
    return round(total, 4), n


def milestone_delays(ms: pd.DataFrame, rule: dict) -> pd.DataFrame:
    out = ms.copy()
    end = out["actual_date"].where(out["status"] == "done", out["forecast_date"])
    out["delay_days"] = (pd.to_datetime(end) - pd.to_datetime(out["planned_date"])).dt.days
    out["rag"] = [("red" if s == "blocked" else rag(d, rule))
                  for s, d in zip(out["status"], out["delay_days"])]
    return out


def compute(tables: dict[str, pd.DataFrame], thresholds: dict,
            as_of: str = config.AS_OF, llm_spend_usd: float = 0.0) -> dict:
    as_of_ts = pd.to_datetime(as_of)
    th = thresholds

    b = tables["budget"]
    planned = b["planned_usd"].astype(float).sum()
    actual = b["actual_usd"].astype(float).sum() + llm_spend_usd
    variance = round((actual - planned) / planned * 100, 2)

    ms = milestone_delays(tables["milestone"], th["milestone_delay_days"])
    worst_delay = int(ms["delay_days"].max())
    delay_rag = worst(rag(worst_delay, th["milestone_delay_days"]), *ms["rag"])

    r = tables["risk"]
    score = r["likelihood"].astype(int) * r["impact"].astype(int)
    high = r[(r["status"] != "closed") & (score >= th["high_risk_score"])]

    a = tables["action"]
    overdue = a[(a["status"] == "open") & (pd.to_datetime(a["due_date"]) < as_of_ts)]

    indicators = {
        "budget_variance_pct": {"value": variance, "rag": rag(variance, th["budget_variance_pct"]),
                                "detail": {"planned_usd": round(planned, 2), "actual_usd": round(actual, 2),
                                           "llm_spend_usd": llm_spend_usd}},
        "milestone_delay_days": {"value": worst_delay, "rag": delay_rag,
                                 "detail": {"blocked": ms.loc[ms["status"] == "blocked", "record_id"].tolist()}},
        "open_high_risks": {"value": len(high), "rag": rag(len(high), th["open_high_risks"]),
                            "detail": {"ids": high["record_id"].tolist()}},
        "overdue_actions": {"value": len(overdue), "rag": rag(len(overdue), th["overdue_actions"]),
                            "detail": {"ids": overdue["record_id"].tolist()}},
    }
    launch = ms[ms["is_launch"] == "true"].iloc[0]
    deps = {d.strip() for d in launch["depends_on"].split(";") if d.strip()}
    launch_rag = worst(launch["rag"], *ms.loc[ms["record_id"].isin(deps), "rag"])
    return {
        "project_id": config.PROJECT_ID,
        "as_of": as_of,
        "indicators": indicators,
        "launch": {"record_id": launch["record_id"], "rag": launch_rag,
                   "planned_date": launch["planned_date"], "forecast_date": launch["forecast_date"]},
        "overall_rag": worst(*(i["rag"] for i in indicators.values()), launch_rag),
        "by_workstream": by_workstream(ms),
    }


def by_workstream(ms: pd.DataFrame) -> dict:
    """Drill-down: worst milestone colour per CPMAI phase."""
    return {ws: worst(*ms.loc[ms["workstream"] == ws, "rag"]) for ws in config.WORKSTREAMS}


def exceptions(tables: dict[str, pd.DataFrame], status: dict, thresholds: dict) -> list[dict]:
    """Every red item with owner, impact, next action and decision needed."""
    ms = milestone_delays(tables["milestone"], thresholds["milestone_delay_days"])
    items = []
    for _, m in ms[ms["rag"] == "red"].iterrows():
        late = f"{m['delay_days']} days late" if m["delay_days"] > 0 else ""
        why = ", ".join(x for x in ("blocked" if m["status"] == "blocked" else "", late) if x)
        items.append(_item(m, why))
    launch = status["launch"]
    if launch["rag"] == "red" and launch["record_id"] not in {i["record_id"] for i in items}:
        row = ms[ms["record_id"] == launch["record_id"]].iloc[0]
        items.append(_item(row, "depends on a red or blocked milestone"))
    ind = status["indicators"]
    for name, table in (("open_high_risks", "risk"), ("overdue_actions", "action")):
        if ind[name]["rag"] == "red":
            df = tables[table]
            for _, row in df[df["record_id"].isin(ind[name]["detail"]["ids"])].iterrows():
                items.append(_item(row, name.replace("_", " ")))
    if ind["budget_variance_pct"]["rag"] == "red":
        items.append({"record_id": "BUDGET", "title": "Budget over plan", "why_red":
                      f"{ind['budget_variance_pct']['value']}% over plan to date",
                      "owner": "AI project manager", "business_impact": "Less money for later phases",
                      "next_action": "Re-forecast cost at completion", "decision_required": "Approve re-forecast"})
    for _, d in tables["decision"][tables["decision"]["status"] == "pending"].iterrows():
        items.append(_item(d, "pending decision") | {"options": d["options"].split(";")})
    return items


def _item(row, why: str) -> dict:
    blank = lambda v: v if str(v).strip() else "MISSING"
    return {"record_id": row["record_id"], "title": row["title"], "why_red": why,
            "owner": blank(row["owner"]), "business_impact": blank(row["business_impact"]),
            "next_action": blank(row["next_action"]), "decision_required": blank(row["decision_required"])}
