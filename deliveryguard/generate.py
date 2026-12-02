"""Generate the simulated project: one CSV per record type.

The scenario is written by hand so the demo story is controlled: at baseline
everything is green except one amber risk. The seed only adds small, bounded
noise to budget actuals, so the same seed always gives the same files.
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

from . import config
from .schema import fields_for

P = config.PROJECT_ID
UPDATED = config.AS_OF

# Owners are roles, not people. This is a simulated project.
SPONSOR = "Project sponsor (Head of Retail Campaigns)"
PM = "AI project manager"
ML = "ML lead"
DATA = "Data engineering lead"
OPS = "Call-centre operations lead"
RISK = "Model risk officer"


def _rec(record_type, record_id, workstream, title, status, owner, due_date,
         biz_impact, next_action="", decision_required="", **extra) -> dict:
    row = {
        "project_id": P, "record_type": record_type, "record_id": record_id,
        "workstream": workstream, "title": title, "status": status, "owner": owner,
        "due_date": due_date, "updated_at": UPDATED, "business_impact": biz_impact,
        "next_action": next_action, "decision_required": decision_required,
        "simulated": "true",
    }
    row.update(extra)
    return row


def _milestones() -> list[dict]:
    m = lambda rid, ws, title, owner, planned, status, forecast="", actual="", launch="false", deps="", impact="": _rec(
        "milestone", rid, ws, title, status, owner, planned, impact,
        planned_date=planned, forecast_date=forecast, actual_date=actual,
        is_launch=launch, depends_on=deps)
    return [
        m("M-BU-1", "business_understanding", "Business case and success metric signed off", SPONSOR,
          "2026-11-13", "done", actual="2026-11-13", impact="Defines what 'working' means for the campaign"),
        m("M-DU-1", "data_understanding", "Data access approved and dataset profiled", DATA,
          "2026-11-27", "done", actual="2026-11-30", impact="Model work cannot start without data"),
        m("M-DP-1", "data_preparation", "Feature set frozen and leakage review passed", DATA,
          "2026-12-11", "done", actual="2026-12-11", impact="Prevents a model that only looks good on paper"),
        m("M-MD-1", "model_development", "Candidate models trained and tracked", ML,
          "2027-01-08", "done", actual="2027-01-08", impact="Gives evaluation a ranked shortlist"),
        m("M-ME-1", "model_evaluation", "Model evaluation gate signed off", RISK,
          "2027-01-22", "in_progress", forecast="2027-01-22", deps="M-MD-1",
          impact="No launch without a model that meets the agreed recall"),
        m("M-OP-1", "operationalization", "Pilot in the call-centre tool", OPS,
          "2027-02-12", "planned", forecast="2027-02-12", deps="M-ME-1",
          impact="Agents need the call list inside their existing tool"),
        m("M-OP-2", "operationalization", "Launch: campaign go-live", SPONSOR,
          "2027-03-01", "planned", forecast="2027-03-01", launch="true", deps="M-ME-1;M-OP-1",
          impact="Q1 campaign revenue target depends on this date"),
    ]


def _budget(rng: random.Random) -> list[dict]:
    plan = [  # planned spend to date, USD (simulated)
        ("business_understanding", "people", 18_000),
        ("data_understanding", "people", 26_000),
        ("data_preparation", "people", 34_000),
        ("model_development", "people", 41_000),
        ("model_development", "compute", 6_000),
        ("model_evaluation", "people", 9_000),
        ("operationalization", "vendor", 12_000),
    ]
    rows = []
    for i, (ws, cat, planned) in enumerate(plan, start=1):
        # Bounded noise: each line within +/-3% of plan, so baseline stays green.
        actual = round(planned * (1 + rng.uniform(-0.03, 0.03)), 2)
        rows.append(_rec("budget", f"B-{i}", ws, f"{ws.replace('_', ' ').title()} {cat}", "booked",
                         PM, config.AS_OF, "Spend to date against plan",
                         category=cat, planned_usd=planned, actual_usd=actual))
    return rows


def _risks() -> list[dict]:
    r = lambda rid, ws, title, status, owner, lik, imp, mit, impact, nxt="": _rec(
        "risk", rid, ws, title, status, owner, "", impact, next_action=nxt,
        likelihood=lik, impact=imp, mitigation=mit)
    return [
        r("R-1", "business_understanding", "Success metric not agreed with call-centre ops", "closed", SPONSOR,
          2, 3, "Agreed recall-first metric in kickoff", "Wrong target would waste the campaign budget"),
        r("R-2", "data_understanding", "Consent scope for campaign data unclear", "mitigating", DATA,
          2, 4, "Privacy review booked", "Could block use of some fields"),
        # The one amber item at baseline. It foreshadows the demo's turning point.
        r("R-3", "model_evaluation", "Model recall may fall below the agreed threshold", "open", ML,
          3, 5, "Threshold tuning and a second algorithm in Observatory",
          "Missed buyers mean lost campaign revenue", nxt="Review Observatory gate result on Jan 22"),
        r("R-4", "operationalization", "Call-centre tool integration slips", "open", OPS,
          2, 3, "Vendor sprint reserved", "Pilot date could move"),
    ]


def _issues() -> list[dict]:
    return [
        _rec("issue", "I-1", "data_understanding", "Two source tables used different date formats", "resolved",
             DATA, "2026-11-28", "Delayed profiling by 3 days", severity="low", linked_record_id="M-DU-1"),
    ]


def _actions() -> list[dict]:
    a = lambda rid, ws, title, status, owner, due, link, impact: _rec(
        "action", rid, ws, title, status, owner, due, impact, linked_record_id=link)
    return [
        a("A-1", "data_understanding", "Complete privacy review of consent scope", "open", DATA,
          "2027-01-29", "R-2", "Unblocks optional fields"),
        a("A-2", "model_evaluation", "Agree the recall threshold in writing with the sponsor", "done", PM,
          "2026-12-18", "M-ME-1", "Makes the gate objective"),
        a("A-3", "model_evaluation", "Run threshold tuning on validation data", "done", ML,
          "2027-01-20", "R-3", "Evidence for the gate"),
        a("A-4", "operationalization", "Confirm vendor sprint dates", "open", OPS,
          "2027-01-27", "R-4", "Protects the pilot date"),
        a("A-5", "operationalization", "Draft agent call script for the pilot", "open", OPS,
          "2027-02-01", "M-OP-1", "Agents need guidance on day one"),
    ]


def _decisions() -> list[dict]:
    return [
        _rec("decision", "D-1", "data_understanding", "Approve data access scope for the model", "made",
             SPONSOR, "2026-11-20", "Allowed data work to start",
             options="Full scope;Reduced scope", decided_option="Reduced scope", decided_by=SPONSOR),
    ]


def build_tables(seed: int = config.SEED) -> dict[str, pd.DataFrame]:
    rng = random.Random(seed)
    raw = {
        "milestone": _milestones(),
        "budget": _budget(rng),
        "risk": _risks(),
        "issue": _issues(),
        "action": _actions(),
        "decision": _decisions(),
    }
    return {t: pd.DataFrame(rows, columns=fields_for(t)).astype(str) for t, rows in raw.items()}


def write_tables(tables: dict[str, pd.DataFrame], out_dir: Path = config.DATA_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for record_type, df in tables.items():
        path = out_dir / f"{record_type}s.csv"
        df.to_csv(path, index=False)
        paths.append(path)
    return paths


def read_tables(in_dir: Path = config.DATA_DIR) -> dict[str, pd.DataFrame]:
    return {
        t: pd.read_csv(in_dir / f"{t}s.csv", dtype=str, keep_default_na=False)
        for t in config.RECORD_TYPES
    }
