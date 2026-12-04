"""Indicators, thresholds, the Observatory gate and the exceptions panel."""
import json

import pytest

from deliveryguard.events import build_events, write_events
from deliveryguard.gate import GateError, apply_gate, load_gate, status_date
from deliveryguard.indicators import compute, exceptions, load_llm_spend, rag
from conftest import FIXTURES

RULE = {"green_max": 3, "amber_max": 10}


@pytest.mark.parametrize("value,expected", [(0, "green"), (3, "green"), (4, "amber"),
                                            (10, "amber"), (11, "red")])
def test_threshold_edges(value, expected):
    assert rag(value, RULE) == expected


def test_baseline_story_all_green_but_one_amber_risk(tables, th):
    s = compute(tables, th)
    colors = {k: v["rag"] for k, v in s["indicators"].items()}
    assert colors == {"budget_variance_pct": "green", "milestone_delay_days": "green",
                      "open_high_risks": "amber", "overdue_actions": "green"}
    assert s["launch"]["rag"] == "green"
    assert exceptions(tables, s, th) == []


def test_failed_gate_turns_launch_red_with_owner_and_options(tables, th):
    gate = load_gate(FIXTURES / "gate_fail.json")
    after = apply_gate(tables, gate, th)
    s = compute(after, th, as_of=status_date(gate))
    assert s["as_of"] == "2027-01-22"
    assert s["indicators"]["overdue_actions"]["rag"] == "green"
    assert s["launch"]["rag"] == "red"
    assert s["by_workstream"]["model_evaluation"] == "red"
    assert s["launch"]["forecast_date"] == "2027-03-15"  # moved by gate_rework_days
    exc = exceptions(after, s, th)
    ids = {e["record_id"] for e in exc}
    assert {"M-ME-1", "M-OP-2", "D-GATE"} <= ids
    for e in exc:
        assert "MISSING" not in (e["owner"], e["business_impact"], e["next_action"]), e
    decision = next(e for e in exc if e["record_id"] == "D-GATE")
    assert len(decision["options"]) == 2
    # The original tables are untouched.
    assert compute(tables, th)["launch"]["rag"] == "green"


def test_passed_gate_keeps_launch_green(tables, th):
    after = apply_gate(tables, load_gate(FIXTURES / "gate_pass.json"), th)
    s = compute(after, th)
    assert s["launch"]["rag"] == "green"
    ms = after["milestone"].set_index("record_id")
    assert ms.loc["M-ME-1", "status"] == "done"


def test_contradictory_gate_is_refused(tmp_path):
    with pytest.raises(GateError):
        load_gate(FIXTURES / "gate_contradiction.json")
    bad = tmp_path / "g.json"
    bad.write_text(json.dumps({"run_id": "x", "metric": "val_recall"}))
    with pytest.raises(GateError):
        load_gate(bad)


def test_claude_api_spend_counts_in_budget(tables, th):
    spend, calls = load_llm_spend(FIXTURES / "llm.jsonl")
    assert (spend, calls) == (1.0, 2)
    base = compute(tables, th)["indicators"]["budget_variance_pct"]["detail"]["actual_usd"]
    with_llm = compute(tables, th, llm_spend_usd=spend)["indicators"]["budget_variance_pct"]["detail"]["actual_usd"]
    assert round(with_llm - base, 2) == 1.0
    assert load_llm_spend(FIXTURES / "missing.jsonl") == (0.0, 0)


def test_overdue_and_high_risks_go_red(tables, th):
    tables["action"]["due_date"] = "2027-01-01"
    tables["action"]["status"] = "open"
    tables["risk"]["status"] = "open"
    tables["risk"]["likelihood"] = "5"
    tables["risk"]["impact"] = "5"
    s = compute(tables, th)
    assert s["indicators"]["overdue_actions"]["rag"] == "red"
    assert s["indicators"]["open_high_risks"]["rag"] == "red"
    exc = exceptions(tables, s, th)
    assert any(e["record_id"] == "A-1" for e in exc)


def test_event_ids_stable_and_unique(tables, th, tmp_path):
    gate = load_gate(FIXTURES / "gate_fail.json")
    after = apply_gate(tables, gate, th)
    s = compute(after, th)
    first = build_events(after, gate, s)
    # A record changed by the gate gets a later timestamp, so Splunk keeps the newer version.
    base = {e["record_id"]: e for e in build_events(tables)["deliveryguard:milestone"]}
    for e in first["deliveryguard:milestone"]:
        if e["record_id"] == "M-OP-2":
            assert e["timestamp"] > base["M-OP-2"]["timestamp"]
            assert e["event_id"] != base["M-OP-2"]["event_id"]
    second = build_events(after, gate, s)
    ids = [e["event_id"] for evs in first.values() for e in evs]
    assert len(ids) == len(set(ids))
    assert ids == [e["event_id"] for evs in second.values() for e in evs]
    paths = write_events(first, tmp_path)
    assert {p.name for p in paths} >= {"milestone.jsonl", "gate.jsonl", "indicator.jsonl"}
    assert all(json.loads(line)["simulated"] for line in (tmp_path / "risk.jsonl").read_text().splitlines())


# --- No evidence is never a pass -------------------------------------------

from deliveryguard.gate import apply_evidence  # noqa: E402


def test_missing_gate_before_due_is_pending_and_changes_nothing(tables, th):
    after, ev = apply_evidence(tables, None, "2027-01-21", th)
    assert ev["state"] == "pending"
    assert compute(after, th, as_of="2027-01-21")["launch"]["rag"] == "green"


def test_missing_gate_after_due_turns_launch_red(tables, th):
    after, ev = apply_evidence(tables, None, "2027-01-25", th)
    assert ev["state"] == "missing"
    s = compute(after, th, as_of="2027-01-25")
    assert s["launch"]["rag"] == "red"
    exc = exceptions(after, s, th)
    me = next(e for e in exc if e["record_id"] == "M-ME-1")
    assert "No valid gate evidence (missing)" in me["next_action"]
    assert any(e["record_id"] == "M-OP-2" for e in exc)
    for e in exc:
        assert "MISSING" not in (e["owner"], e["business_impact"], e["next_action"], e["decision_required"]), e
    assert "I-GATE-EVIDENCE" in set(after["issue"]["record_id"])


def test_stale_passed_gate_is_not_a_pass(tables, th):
    gate = load_gate(FIXTURES / "gate_pass.json")  # decided 2027-01-22
    fresh, ev = apply_evidence(tables, gate, "2027-01-30", th)
    assert ev["state"] == "passed"
    assert compute(fresh, th, as_of="2027-01-30")["launch"]["rag"] == "green"
    late = "2027-02-20"  # 29 days later, over gate_max_age_days
    stale, ev = apply_evidence(tables, gate, late, th)
    assert ev["state"] == "stale"
    s = compute(stale, th, as_of=late)
    assert s["launch"]["rag"] == "red"
    ms = stale["milestone"].set_index("record_id")
    assert ms.loc["M-ME-1", "status"] == "blocked"


def test_gate_dated_after_status_date_is_refused(tables, th):
    with pytest.raises(GateError):
        apply_evidence(tables, load_gate(FIXTURES / "gate_pass.json"), "2027-01-10", th)


def test_thresholds_are_labeled_illustrative_and_explained(th):
    assert "ILLUSTRATIVE" in th["_note"]
    for name in ("budget_variance_pct", "milestone_delay_days", "open_high_risks", "overdue_actions"):
        assert th[name]["why"]
    assert th["high_risk_score"] == 15 and th["high_risk_score_why"]


def test_gate_data_source_is_reported_and_extra_fields_tolerated(tables, th, tmp_path):
    from deliveryguard.gate import is_real
    g = json.loads((FIXTURES / "gate_pass.json").read_text())
    assert not is_real(g)  # fixtures carry no data_source: never shown as real
    g.update({"data_source": "synthetic", "mlflow_run_id": "abc", "algorithm": "lr",
              "params": {"C": 1.0}, "precision": 0.4, "threshold_status": "illustrative draft"})
    path = tmp_path / "quality_gate.json"
    path.write_text(json.dumps(g))
    loaded = load_gate(path)
    _, ev = apply_evidence(tables, loaded, "2027-01-22", th)
    assert ev["state"] == "passed" and ev["data_source"] == "synthetic"
    assert not is_real(loaded)
    loaded["data_source"] = "uci"
    assert is_real(loaded)
