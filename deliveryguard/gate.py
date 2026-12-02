"""Import the Observatory quality-gate result and apply it to the project.

Contract with Observatory (outputs/quality_gate.json):
    {"run_id": str, "metric": str, "threshold": float, "value": float,
     "passed": bool, "decided_at": "YYYY-MM-DD..."}

A failed gate is the demo's turning point: the Model Evaluation milestone is
blocked, everything that depends on it moves out by the rework estimate, and
the sponsor gets a decision request.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import config

REQUIRED = {"run_id": str, "metric": str, "threshold": (int, float),
            "value": (int, float), "passed": bool, "decided_at": str}
GATE_MILESTONE = "M-ME-1"


class GateError(ValueError):
    pass


def load_gate(path: Path) -> dict:
    with open(path) as f:
        gate = json.load(f)
    for key, kind in REQUIRED.items():
        if key not in gate:
            raise GateError(f"gate file is missing '{key}'")
        if not isinstance(gate[key], kind) or (kind != bool and isinstance(gate[key], bool)):
            raise GateError(f"gate field '{key}' has the wrong type")
    # Refuse a result that contradicts itself, instead of guessing which part is right.
    if gate["passed"] != (gate["value"] >= gate["threshold"]):
        raise GateError("gate 'passed' does not match value >= threshold")
    if pd.isna(pd.to_datetime(gate["decided_at"], errors="coerce")):
        raise GateError("gate 'decided_at' is not a date")
    return gate


def status_date(gate: dict | None) -> str:
    """Status is computed as of the baseline date, or the gate date if later."""
    if gate is None:
        return config.AS_OF
    return str(max(pd.to_datetime(config.AS_OF), pd.to_datetime(gate["decided_at"])).date())


def _dependents(ms: pd.DataFrame, root: str) -> set[str]:
    """Every milestone that depends on root, directly or through others."""
    found, frontier = set(), {root}
    while frontier:
        nxt = set()
        for _, row in ms.iterrows():
            deps = {d.strip() for d in str(row["depends_on"]).split(";") if d.strip()}
            if deps & frontier and row["record_id"] not in found:
                nxt.add(row["record_id"])
        found |= nxt
        frontier = nxt
    return found


def apply_gate(tables: dict[str, pd.DataFrame], gate: dict, thresholds: dict) -> dict[str, pd.DataFrame]:
    """Return new tables with the gate result applied. Inputs are not changed."""
    t = {k: v.copy() for k, v in tables.items()}
    ms = t["milestone"]
    idx = ms.index[ms["record_id"] == GATE_MILESTONE]
    if len(idx) != 1:
        raise GateError(f"milestone {GATE_MILESTONE} not found")
    i = idx[0]
    decided = str(pd.to_datetime(gate["decided_at"]).date())
    evidence = (f"{gate['metric']} {gate['value']:.2f} vs threshold {gate['threshold']:.2f} "
                f"(Observatory run {gate['run_id']})")

    if gate["passed"]:
        ms.loc[i, ["status", "actual_date", "updated_at"]] = ["done", decided, decided]
        ms.loc[i, "next_action"] = "None: gate passed"
        return t

    days = int(thresholds["gate_rework_days"])
    shift = lambda d: str((pd.to_datetime(d) + pd.Timedelta(days=days)).date())
    ms.loc[i, ["status", "updated_at"]] = ["blocked", decided]
    ms.loc[i, "forecast_date"] = shift(ms.loc[i, "forecast_date"])
    ms.loc[i, "next_action"] = "ML lead to retune or retrain and re-run the gate"
    ms.loc[i, "decision_required"] = "Sponsor: delay launch or reduce launch scope"
    for j in ms.index[ms["record_id"].isin(_dependents(ms, GATE_MILESTONE))]:
        ms.loc[j, "forecast_date"] = shift(ms.loc[j, "forecast_date"])
        ms.loc[j, "updated_at"] = decided
        ms.loc[j, "next_action"] = f"Waiting on {GATE_MILESTONE} (model evaluation gate)"
        ms.loc[j, "decision_required"] = "Sponsor: delay launch or reduce launch scope"

    base = {"project_id": config.PROJECT_ID, "workstream": "model_evaluation",
            "updated_at": decided, "simulated": "true"}
    issue = dict(base, record_type="issue", record_id="I-GATE", status="open",
                 title=f"Model evaluation gate failed: {evidence}", owner="ML lead",
                 due_date=shift(decided), severity="high", linked_record_id=GATE_MILESTONE,
                 business_impact="Model would miss more likely buyers than the sponsor agreed to",
                 next_action="Retune threshold or retrain, then re-run the gate",
                 decision_required="")
    decision = dict(base, record_type="decision", record_id="D-GATE", status="pending",
                    title="How to respond to the failed model evaluation gate",
                    owner="Project sponsor (Head of Retail Campaigns)", due_date=decided,
                    business_impact=f"Launch moves {days} days unless scope changes",
                    next_action="Sponsor to choose an option at the next steering meeting",
                    decision_required="Choose: delay launch or launch to a smaller segment",
                    options=f"Delay launch {days} days;Launch to a smaller customer segment",
                    decided_option="", decided_by="")
    t["issue"] = pd.concat([t["issue"], pd.DataFrame([issue])[t["issue"].columns]], ignore_index=True)
    t["decision"] = pd.concat([t["decision"], pd.DataFrame([decision])[t["decision"].columns]],
                              ignore_index=True)
    return t
