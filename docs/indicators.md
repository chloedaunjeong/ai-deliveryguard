# Indicators, thresholds and rationale

**These thresholds are illustrative prototype rules for a simulated project, not a validated governance policy.** They are not taken from a published standard. The values live in `config/thresholds.json`, each with a `why` line; the code is `deliveryguard/indicators.py`; the SPL drafts are in `splunk/searches.spl`.

| Indicator | Definition | Green | Amber | Red | Why this cutoff |
| --- | --- | --- | --- | --- | --- |
| Budget variance | (actual + Claude API spend − plan) ÷ plan × 100, to date | ≤ 5% | ≤ 10% | > 10% | Small overruns are normal noise; above 10% later phases are likely underfunded |
| Milestone delay | worst (actual or forecast − planned) in days; a blocked milestone is red whatever the days | ≤ 3 | ≤ 10 | > 10 | 3 days fits one weekly reporting cycle; beyond about two working weeks dependent milestones usually move |
| Open high risks | count of risks not closed with likelihood × impact ≥ 15 | 0 | 1–2 | ≥ 3 | One or two need watching; three at once puts the plan in doubt |
| Overdue actions | count of open actions past their due date | 0 | 1–3 | ≥ 4 | Four or more suggests owners are not keeping up |

**High risk = score of 15 or more.** Likelihood and impact are each 1 to 5, so the score runs to 25. 15 means at least 3 × 5 (possible, severe) or 5 × 3 (near certain, major).

## Launch status and overall status

- **Launch** is red if the launch milestone or any milestone it depends on is red (late beyond 10 days, or blocked).
- **Overall** is the worst colour of the four indicators and the launch.

## Model gate evidence (from AI Experiment Observatory)

| Evidence | Rule | Effect |
| --- | --- | --- |
| Passed | result passed and is ≤ 14 days old | M-ME-1 done |
| Failed | result failed and is ≤ 14 days old | M-ME-1 blocked; dependants move out 14 days (rework estimate); launch red; sponsor decision D-GATE |
| Pending | no result, gate not yet due | no change |
| Missing | no result, gate due date passed | M-ME-1 blocked; launch red; issue I-GATE-EVIDENCE |
| Stale | result older than 14 days, even a pass | same as Missing |

No evidence is never a pass (DECISIONS.md D14).

## Exceptions view

Every red item is listed with **owner, business impact, next action and decision required**, plus each pending decision with its options. A blank in any of those fields shows as `MISSING` rather than being hidden.
