"""Step 3: write JSONL events for Splunk file ingestion (outputs/events/).

    python scripts/03_export_events.py [--gate G] [--llm L] [--as-of YYYY-MM-DD]
Upload each file in Splunk: Settings > Add Data > Upload, sourcetype _json,
index deliveryguard. See splunk/README.md.
"""
import argparse

import _path  # noqa: F401
from deliveryguard import config
from deliveryguard.events import build_events, write_events
from deliveryguard.gate import apply_evidence, load_gate, status_date
from deliveryguard.generate import read_tables
from deliveryguard.indicators import compute, load_llm_spend
from deliveryguard.schema import assert_valid

p = argparse.ArgumentParser()
p.add_argument("--gate")
p.add_argument("--llm")
p.add_argument("--as-of")
args = p.parse_args()

th = config.load_thresholds()
tables = read_tables()
assert_valid(tables)
gate = load_gate(args.gate) if args.gate else None
as_of = status_date(gate, args.as_of)
tables, _ = apply_evidence(tables, gate, as_of, th)
spend, _ = load_llm_spend(args.llm) if args.llm else (0.0, 0)
status = compute(tables, th, as_of=as_of, llm_spend_usd=spend)
for path in write_events(build_events(tables, gate, status)):
    print("wrote", path.relative_to(config.ROOT))
