"""Turn records into JSON events for Splunk (one file per event_type).

The type lives in an `event_type` field rather than `sourcetype`, so it never
clashes with Splunk's own sourcetype when files are uploaded as _json.

Each event gets a stable event_id built from what it is and when it changed.
Re-exporting the same data gives the same IDs, so `dedup event_id` in SPL
removes repeats if a file is uploaded twice.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from . import config

NUMERIC = {"planned_usd", "actual_usd", "likelihood", "impact"}


def event_id(*parts) -> str:
    return hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16]


def _clean(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if k in NUMERIC and str(v).strip():
            out[k] = float(v)
        elif k in ("simulated", "is_launch"):
            out[k] = str(v).lower() == "true"
        else:
            out[k] = v
    return out


def build_events(tables: dict[str, pd.DataFrame], gate: dict | None = None,
                 status: dict | None = None) -> dict[str, list[dict]]:
    events: dict[str, list[dict]] = {}
    for record_type, df in tables.items():
        st = f"deliveryguard:{record_type}"
        for row in df.to_dict("records"):
            ev = _clean(row)
            ev["event_type"] = st
            ev["timestamp"] = ev["updated_at"]
            ev["event_id"] = event_id(st, ev["record_id"], ev["updated_at"], ev["status"])
            events.setdefault(st, []).append(ev)
    if gate is not None:
        ev = dict(gate, event_type="deliveryguard:gate", source_system="ai-experiment-observatory",
                  project_id=config.PROJECT_ID, timestamp=gate["decided_at"])
        ev["event_id"] = event_id("gate", gate["run_id"], gate["decided_at"])
        events["deliveryguard:gate"] = [ev]
    if status is not None:
        evs = []
        for name, ind in status["indicators"].items():
            evs.append({"event_type": "deliveryguard:indicator", "project_id": config.PROJECT_ID,
                        "timestamp": status["as_of"], "indicator": name, "value": ind["value"],
                        "rag": ind["rag"], "computed_by": "python_reference",
                        "event_id": event_id("indicator", name, status["as_of"], ind["value"])})
        events["deliveryguard:indicator"] = evs
    return events


def write_events(events: dict[str, list[dict]], out_dir: Path = config.EVENTS_DIR) -> list[Path]:
    """Overwrite one JSONL file per event_type."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for st, evs in events.items():
        path = out_dir / f"{st.split(':')[1]}.jsonl"
        with open(path, "w") as f:
            for ev in evs:
                f.write(json.dumps(ev, default=str) + "\n")
        paths.append(path)
    return paths
