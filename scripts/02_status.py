"""Step 2: compute the four indicators, launch status and exceptions.

    python scripts/02_status.py                                  # baseline
    python scripts/02_status.py --gate ../ai-experiment-observatory/outputs/quality_gate.json
    python scripts/02_status.py --gate G --llm ../ai-experiment-observatory/outputs/events/llm.jsonl
    python scripts/02_status.py --as-of 2027-01-25           # no gate after it was due: launch red

Writes outputs/status.json and outputs/exceptions.json.
"""
import argparse
import json

import _path  # noqa: F401
from deliveryguard import config
from deliveryguard.gate import apply_evidence, load_gate, status_date
from deliveryguard.generate import read_tables
from deliveryguard.indicators import compute, exceptions, load_llm_spend
from deliveryguard.schema import assert_valid

p = argparse.ArgumentParser()
p.add_argument("--gate", help="Observatory quality_gate.json")
p.add_argument("--llm", help="Observatory llm.jsonl (Claude API calls)")
p.add_argument("--as-of", help="status date YYYY-MM-DD (default: baseline date, or the gate date if later)")
args = p.parse_args()

th = config.load_thresholds()
tables = read_tables()
assert_valid(tables)
gate = load_gate(args.gate) if args.gate else None
as_of = status_date(gate, args.as_of)
tables, evidence = apply_evidence(tables, gate, as_of, th)
spend, calls = load_llm_spend(args.llm) if args.llm else (0.0, 0)

status = compute(tables, th, as_of=as_of, llm_spend_usd=spend)
status["gate"] = gate
status["gate_evidence"] = evidence
status["llm_calls"] = calls
exc = exceptions(tables, status, th)

config.OUTPUT_DIR.mkdir(exist_ok=True)
(config.OUTPUT_DIR / "status.json").write_text(json.dumps(status, indent=2, default=str))
(config.OUTPUT_DIR / "exceptions.json").write_text(json.dumps(exc, indent=2))

print(f"{config.PROJECT_NAME}, as of {status['as_of']} (SIMULATED DATA)\n")
for name, ind in status["indicators"].items():
    print(f"  {name:<22} {str(ind['value']):>8}  {ind['rag'].upper()}")
l = status["launch"]
print(f"\n  launch {l['record_id']}: {l['rag'].upper()}  planned {l['planned_date']}, forecast {l['forecast_date']}")
print(f"  overall: {status['overall_rag'].upper()}")
print(f"  model gate evidence: {evidence['state'].upper()} ({evidence['reason']})")
if gate is not None:
    src = evidence["data_source"]
    label = "real Observatory run on the UCI data" if src == "uci" else f"NOT A REAL RESULT (data_source: {src})"
    print(f"  gate source: {label}")
if args.llm:
    print(f"  Claude API spend from Observatory: USD {spend} over {calls} calls")
print(f"\n{len(exc)} exception(s)")
for e in exc:
    print(f"  - {e['record_id']}: {e['title']} [{e['why_red']}]")
    print(f"      owner: {e['owner']} | next: {e['next_action']} | decision: {e['decision_required']}")
