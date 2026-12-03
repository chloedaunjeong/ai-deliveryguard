# AI DeliveryGuard

**Status: in progress.** Starter code (records, validation, indicators, Observatory gate link) is written and tested. Splunk dashboards are not built yet. All project data is **simulated**.

> "Every week I get a 30-slide status deck. I still can't tell if we'll launch on time, and risks sit in a spreadsheet with no owner."
> (the project sponsor this is built for)

DeliveryGuard gives an AI project sponsor one screen that answers: are we launching on schedule, what is off track, who owns the fix and what decision do I need to make? It is the delivery half of a two-part portfolio. The technical half, [AI Experiment Observatory](https://github.com/chloedaunjeong/ai-experiment-observatory), sends its model quality-gate result here, so a real technical result changes the business status.

## How it works

```
data/simulated/*.csv ──► validate ──► 4 indicators + launch status ──► outputs/status.json
 (6 record types,          (schema,       (Python reference)            outputs/exceptions.json
  6 CPMAI phases)           owners)              ▲                              │
                                                 │                              ▼
          Observatory quality_gate.json ─────────┘          outputs/events/*.jsonl ──► Splunk
          Observatory llm.jsonl (Claude API spend)                                     (SPL, Dashboard Studio)
```

The simulated project is the same retail bank call-campaign model that Observatory trains. Its workstreams are the six CPMAI phases: business understanding, data understanding, data preparation, model development, model evaluation and operationalization.

## Records

Six record types share one set of core fields, so one search works across all of them:
`project_id, record_type, record_id, workstream, title, status, owner, due_date, updated_at, business_impact, next_action, decision_required, simulated`.

| Type | Extra fields |
| --- | --- |
| milestone | planned_date, forecast_date, actual_date, is_launch, depends_on |
| budget | category, planned_usd, actual_usd |
| risk | likelihood (1 to 5), impact (1 to 5), mitigation |
| issue | severity, linked_record_id |
| action | linked_record_id |
| decision | options, decided_option, decided_by |

The validator refuses any record with no owner, an unknown status or phase, a bad date, a broken link, or `simulated` not set to true.

## Indicators

| Indicator | Definition | Draft thresholds (green / amber / red) |
| --- | --- | --- |
| Budget variance | (actual + Claude API spend − plan) / plan, to date | ≤ 5% / ≤ 10% / above |
| Milestone delay | worst (actual or forecast − planned) in days; a blocked milestone is red | ≤ 3 / ≤ 10 / above |
| Open high risks | open risks with likelihood × impact ≥ 15 | 0 / 1 to 2 / 3 or more |
| Overdue actions | open actions past their due date | 0 / 1 to 3 / 4 or more |

Thresholds live in `config/thresholds.json` and are explained in [DECISIONS.md](DECISIONS.md). The launch is red if the launch milestone or anything it depends on is red. The exceptions panel lists every red item with its owner, business impact, next action and the decision needed.

## The Observatory link

Observatory writes `outputs/quality_gate.json`:

```json
{"run_id": "...", "metric": "val_recall", "threshold": 0.60, "value": 0.00, "passed": false, "decided_at": "YYYY-MM-DD"}
```

If the gate failed, the Model Evaluation milestone is blocked, every milestone that depends on it moves out by the rework estimate, and a pending sponsor decision is created with two options. A gate file whose `passed` does not match `value >= threshold` is refused.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest                                   # 22 tests
python scripts/01_generate.py            # simulated records -> data/simulated/, validated
python scripts/02_status.py              # baseline: all green except one amber risk
python scripts/02_status.py --gate ../ai-experiment-observatory/outputs/quality_gate.json \
                            --llm  ../ai-experiment-observatory/outputs/events/llm.jsonl
python scripts/03_export_events.py --gate ...   # JSONL for Splunk, see splunk/README.md
```

`tests/fixtures/` holds made-up gate and cost files for the tests only. They are not results.

## Results

_To be filled in from the real Observatory gate result and the Splunk dashboards. Nothing here is estimated._

## Data and governance

- Every record is simulated and labeled `simulated: true`. Owners are roles, not people. Costs and dates are invented, so nothing here is an achieved saving.
- The only real inputs are the Observatory gate result and Claude API spend, both produced by my own runs.
- In a real deployment: sponsors and the PMO would see every workstream; workstream leads would see their own; budget lines would be limited to the sponsor and finance. Changes to status would come from the source systems with an audit trail, not by editing the dashboard.

## Future integrations (enterprise delivery)

**Not built.** This version reads CSV files and one Observatory file. In an enterprise PMO, each record type would come from the system people already use, mapped onto the same shared fields (`owner`, `status`, `due_date`, `business_impact`, `next_action`, `decision_required`), so the indicators and Splunk searches would not change. **First priority** is marked in bold: Jira, ServiceNow, Splunk and Teams or Webex alerts, the most common tools in enterprise delivery.

| Data it would feed | Tools | What it replaces here |
| --- | --- | --- |
| Work tracking: milestones, issues, actions | **Jira** first, then Azure DevOps, Asana or Smartsheet | `milestones.csv`, `issues.csv`, `actions.csv` |
| Budget and financials | SAP S/4HANA or NetSuite for actual cost; Excel or Google Sheets for smaller teams | `budgets.csv` (`actual_usd`) |
| Risk and incidents | **ServiceNow** | `risks.csv` and incident-type issues |
| Monitoring and alerts | **Splunk** (events already exported); **Microsoft Teams or Webex** alerts, or Slack, when a gate fails or the launch turns red | file upload to Splunk; nobody is notified today |
| Decisions and documents | Confluence or Notion for the decision log | `decisions.csv` |
| Executive reporting | Power BI or Tableau | Splunk Dashboard Studio views built from `outputs/status.json` |
| AI model gates | MLflow, read directly as a go-live check | Observatory's `quality_gate.json` file |

What would have to be decided first: who owns each field when two systems disagree, how often each source syncs, and which people may see budget lines. See D13 in [DECISIONS.md](DECISIONS.md).

## Known limits

- Splunk shows supplied evidence and calculated indicators. It does not know business impact or ownership on its own; people enter those.
- Updates live in the input files. The dashboard is not an editing or approval workflow.
- Status is computed as of a fixed simulated date, so the demo is repeatable.
- The Splunk trial is time-limited, so dashboard JSON, SPL and screenshots are exported into `splunk/`.
