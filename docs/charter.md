# Project brief: AI DeliveryGuard

**Status:** in progress (build Jan 2 to 15, 2027). Portfolio project. **All project records are simulated**; the only real inputs are the AI Experiment Observatory gate result and Claude API spend.

## Goal

Give the sponsor of an AI project one screen that answers "are we launching on schedule?", and for anything off track shows the owner, the business impact, the next action and the decision the sponsor needs to make.

## The problem

> "Every week I get a 30-slide status deck. I still can't tell if we'll launch on time, and risks sit in a spreadsheet with no owner."

Status reports describe activity, not readiness. In an AI project, a model can fail its evaluation late, and that technical fact rarely reaches the launch decision in time.

## Users

| User | Needs from DeliveryGuard |
| --- | --- |
| Project sponsor (simulated: Head of Retail Campaigns) | Launch status, the exceptions, the decision asked of them |
| AI project manager | One source for milestones, budget, risks, actions and decisions |
| Workstream leads (data, ML, model risk, operations) | What they own that is late or red |

## Scope

**In:** six CPMAI phases as workstreams; milestones with dependencies; budget, risks, issues, actions and decisions; four indicators with thresholds; an exceptions view; the Observatory quality gate as a launch input; a Splunk dashboard.

**Out (this version):** live connections to Jira, ServiceNow or finance systems (see Future integrations in the README); editing or approval workflow; more than one project; real company data.

## Assumptions

- The simulated project is the retail bank call-campaign model that Observatory trains, so the gate result is meaningful.
- Owners are roles, not people.
- Status is computed as of a fixed simulated date so the demo is repeatable.
- Thresholds are illustrative prototype rules, not a validated policy (see [indicators.md](indicators.md)).
- Splunk runs as a local trial; dashboards are exported to `splunk/` before it ends.

## Success measures

| Measure | Target | How it is checked |
| --- | --- | --- |
| Every record has an owner and is marked simulated | 100% | the validator refuses anything else (`tests/test_records.py`) |
| Splunk indicators match the Python reference | 4 of 4 identical | compare SPL results with `outputs/status.json` (milestone M2) |
| A failed gate reaches the sponsor | launch red, with owner, impact, next action and decision shown | tests today; the dashboard by Jan 12 |
| Missing or stale gate evidence is never shown as a pass | launch red after the due date | `tests/test_status.py` |
| Demo length | 3 minutes or less | recorded demo (milestone M4) |

What this does **not** measure: money saved or delivery improved at a real company. The records are simulated, so the outcome shown is that the workflow works.
