# Splunk

Status: **not started** (milestones M2 and M3). `searches.spl` is a draft that has not been run yet.

## Load the data (file ingestion, no HEC needed)

1. Run `python scripts/03_export_events.py` (add `--gate` and `--llm` for the Observatory files).
2. In Splunk: Settings > Indexes > New index `deliveryguard`.
3. Settings > Add Data > Upload. Pick one file from `outputs/events/`.
   Source type `_json`, index `deliveryguard`, timestamp from the field `timestamp`.
4. Repeat for each file. Check: `index=deliveryguard | stats count by event_type`
   should match the line counts of the files (`wc -l outputs/events/*.jsonl`).

## Demo order

Upload the baseline files first and show the overview (all green, one amber risk).
Then run the export with `--gate` and upload `gate.jsonl` and the changed
`milestone.jsonl` and `decision.jsonl`. Their timestamps are later, so the
dashboard picks up the new versions and the launch turns red.

## Save into this folder before the trial ends

- `searches.spl`, corrected so every number matches `outputs/status.json`
- `dashboard_overview.json` and `dashboard_model_evaluation.json` (Dashboard Studio source)
- `screenshots/` of each dashboard, baseline and after the gate fails
