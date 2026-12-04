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

| Indicator | Definition | Draft thresholds (green / amber / red) | Why this cutoff (illustrative) |
| --- | --- | --- | --- |
| Budget variance | (actual + Claude API spend − plan) / plan, to date | ≤ 5% / ≤ 10% / above | Small overruns are normal noise; above 10% the later phases are likely underfunded |
| Milestone delay | worst (actual or forecast − planned) in days; a blocked milestone is red | ≤ 3 / ≤ 10 / above | 3 days fits inside one weekly reporting cycle; more than 10 days (about two working weeks) usually moves dependent milestones |
| Open high risks | open risks with likelihood × impact ≥ 15 | 0 / 1 to 2 / 3 or more | One or two need watching; three at once puts the plan itself in doubt |
| Overdue actions | open actions past their due date | 0 / 1 to 3 / 4 or more | Any overdue action is worth a look; four or more suggests owners are not keeping up |

**These are illustrative prototype rules for a simulated project, not a validated governance policy.** I chose them for the demo; they are not taken from a published standard. In a real project the sponsor and PMO would agree them at kickoff and record them in the project charter.

**Why a risk score of 15 is "high":** likelihood and impact are each scored 1 to 5, so the score runs from 1 to 25. A score of 15 or more means at least 3 × 5 (a possible event with severe impact) or 5 × 3 (a near-certain event with major impact). Below that, for example 4 × 3 = 12, the risk is tracked but does not count as high.

Thresholds live in `config/thresholds.json`, each with a `why` line, and the reasoning is in [DECISIONS.md](DECISIONS.md). The launch is red if the launch milestone or anything it depends on is red. The exceptions panel lists every red item with its owner, business impact, next action and the decision needed.

## The Observatory link

Observatory writes `outputs/quality_gate.json`:

```json
{"run_id": "...", "metric": "val_recall", "threshold": 0.60, "value": 0.00, "passed": false, "decided_at": "YYYY-MM-DD"}
```

**No evidence is never a pass.** Every status run classifies the gate evidence first:

| Evidence | When | Effect on the launch |
| --- | --- | --- |
| Passed | a gate result that passed, no older than 14 days | Model Evaluation marked done; launch keeps its own colour |
| Failed | a gate result that failed, no older than 14 days | Model Evaluation blocked; dependent milestones move out by the 14-day rework estimate; launch red; sponsor decision with two options |
| Pending | no gate result, and the gate is not due yet | no change: nothing was expected yet |
| Missing | no gate result, and the gate due date has passed | Model Evaluation blocked; launch red; issue raised with next action "send a fresh gate result" |
| Stale | a gate result older than `gate_max_age_days` (14), even one that passed | treated exactly like Missing |

A gate file whose `passed` does not match `value >= threshold`, or that is dated after the status date, is refused. Try it with `python scripts/02_status.py --as-of 2027-01-25` (no gate after its Jan 22 due date).

## Walkthrough: how an Observatory gate changes DeliveryGuard

The output below is copied from real runs of the scripts. **The project records are simulated, and the gate here is the test fixture `tests/fixtures/gate_fail.json` (recall 0.52 against 0.60), a made-up value.** It will be replaced with the real Observatory gate once that has been run.

**1. Baseline, Jan 21 (the day before the gate is due).** Everything is green except one amber risk, and the gate is pending.

```text
$ python scripts/02_status.py
  budget_variance_pct       -0.87  GREEN
  milestone_delay_days          3  GREEN
  open_high_risks               1  AMBER
  overdue_actions               0  GREEN
  launch M-OP-2: GREEN  planned 2027-03-01, forecast 2027-03-01
  overall: AMBER
  model gate evidence: PENDING (gate result not due until 2027-01-22)
0 exception(s)
```

**2. The gate result arrives and has failed.** Model Evaluation is blocked, the pilot and launch move out by the 14-day rework estimate, and the launch turns red. The status output also says this gate is not a real result.

```text
$ python scripts/02_status.py --gate tests/fixtures/gate_fail.json
  milestone_delay_days         14  RED
  launch M-OP-2: RED  planned 2027-03-01, forecast 2027-03-15
  overall: RED
  model gate evidence: FAILED (val_recall 0.52 vs 0.60)
  gate source: NOT A REAL RESULT (data_source: not stated)
```

**3. The exceptions view tells the sponsor who, what and which decision.**

| Item | Why red | Owner | Next action | Decision needed |
| --- | --- | --- | --- | --- |
| M-ME-1 Model evaluation gate | blocked, 14 days late | Model risk officer | ML lead to retune or retrain and re-run the gate | Sponsor: delay launch or reduce launch scope |
| M-OP-1 Pilot in the call-centre tool | 14 days late | Call-centre operations lead | Waiting on M-ME-1 | same |
| M-OP-2 Launch: campaign go-live | 14 days late | Project sponsor | Waiting on M-ME-1 | same |
| D-GATE Respond to the failed gate | pending decision | Project sponsor | Choose at the next steering meeting | Delay launch 14 days, or launch to a smaller customer segment |

**4. What the sponsor should consider.** Delaying keeps the agreed recall standard but costs two weeks of campaign time. Launching to a smaller segment keeps the date while limiting how many likely buyers a weaker model can miss. Which evidence each option needs is decision D10 in [DECISIONS.md](DECISIONS.md).

If no gate result arrives after Jan 22, or the only result is more than 14 days old, step 2 looks the same but reads `MISSING` or `STALE`: no evidence is never a pass. Try `python scripts/02_status.py --as-of 2027-01-25`.

**Still to come:** the same steps in the Splunk dashboard, using the real Observatory gate (`--gate ../ai-experiment-observatory/outputs/quality_gate.json --as-of <its date>`), with screenshots in `splunk/screenshots/` and a recording in [demo/](demo/).

## Project documents

| Document | What it holds |
| --- | --- |
| [docs/charter.md](docs/charter.md) | Goal, users, scope, assumptions, success measures |
| [docs/delivery-plan.md](docs/delivery-plan.md) | The simulated project's plan across the six CPMAI phases, milestones and dependencies |
| [docs/indicators.md](docs/indicators.md) | Indicator definitions, thresholds, rationale, gate evidence rules |
| [docs/architecture.md](docs/architecture.md) | Architecture diagram and the gate file contract with Observatory |
| [splunk/](splunk/) | Draft SPL, including the exceptions view; dashboard exports go in `splunk/dashboards/` |
| [demo/](demo/) | The demo recording, once made |

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest                                   # 28 tests
python scripts/01_generate.py            # simulated records -> data/simulated/, validated
python scripts/02_status.py              # baseline: all green except one amber risk
python scripts/02_status.py --gate ../ai-experiment-observatory/outputs/quality_gate.json \
                            --llm  ../ai-experiment-observatory/outputs/events/llm.jsonl
python scripts/02_status.py --as-of 2027-01-25   # gate overdue and missing: launch red
python scripts/03_export_events.py --gate ...   # JSONL for Splunk, see splunk/README.md
```

`tests/fixtures/` holds made-up gate and cost files for the tests only. They are not results.

## Results

_To be filled in from the real Observatory gate result and the Splunk dashboards. Nothing here is estimated._

**Dashboard screenshots and a short walkthrough will be added here once the Splunk dashboard is built (planned Jan 12, 2027):** the sponsor's overview, the exceptions panel, and the before and after of a gate result. None exist yet, and no mock-up stands in for them.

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
