# Decision log

One entry per choice: what, why, and what was given up. Newest last. D1 to D7 are already in the starter code; D8 to D12 are yours to make. PM interviewers probe thresholds more than anything else, so write these in your own words.

## D1. Simulate the same bank call-campaign project that Observatory trains
Why: one story across both projects. The gate result that turns the launch red is a real result from a real run, not a made-up number. Given up: a more general demo project.

## D2. Owners are roles, and no record may lack one
Why: the sponsor's complaint is "risks sit in a spreadsheet with no owner", so the validator refuses an ownerless record instead of showing it. Roles also keep real names off a public repo. Given up: some realism.

## D3. Compute every indicator in Python first; SPL must match
Why: a second implementation is how you know a dashboard number is right. If SPL and `outputs/status.json` disagree, one is wrong. This is also what an SE does when a customer asks "how do I know the dashboard is right?" Given up: some duplicated logic.

## D4. File upload into Splunk first, HTTP Event Collector only if time allows
Why: upload needs no token or network setup and is enough for a demo. HEC is the first item on the cut line. Given up: the "live" feel of streaming events.

## D5. Status is computed as of a fixed simulated date (Jan 21, or the gate date if later)
Why: the demo gives the same answer every time, whatever day you run it. Given up: nothing real, since the project is simulated.

## D6. Stable event IDs, and Splunk keeps the newest version of each record
Why: re-uploading a file must not double-count. Each event's ID comes from its type, record, timestamp and status; searches use `dedup record_id` so a record changed by the gate replaces the old one. Given up: a full history view (you can still see it by removing the dedup).

## D7. Refuse a gate file that contradicts itself
Why: if `passed` says true but the value is below the threshold, guessing which part is right would hide a bug in Observatory. Given up: nothing.

## D8. (yours) The four thresholds
The draft values are in `config/thresholds.json`, each with a `why` line, and are labeled as illustrative prototype rules, not a validated policy. For each, write why that number: for example, why a budget overrun of 5% is still green for an AI project, and why 3 days late is green but 4 is amber. Say what you would ask the sponsor before fixing them in a real project.

## D9. (yours) What counts as a high risk
Draft: likelihood × impact ≥ 15 on 1 to 5 scales. Decide whether a 5 × 3 risk (score 15) should count the same as a 3 × 5 one, and whether a single "5 impact" risk should always count.

## D10. (yours) Rework estimate and the two options after a failed gate
Draft: 14 days of rework; the options are "delay launch 14 days" or "launch to a smaller customer segment". Write what evidence each option needs (cost of delay, how the smaller segment lowers the harm of missed buyers), and which one you would recommend as the PM.

## D11. (yours) Which real Observatory result drives the demo
Never edit a number to force the story. If an early Observatory run (for example the default 0.5 threshold) misses the recall gate, that real failure is the demo, and the tuned model passing afterwards is the recovery. If every real run passes, show the pass and say so; the failure path is still proven by the tests.

## D12. (yours) How this would work across 20 AI projects
An interviewer favourite. Note what would change: a project_id per project, one portfolio view sorted by launch risk, shared thresholds with per-project overrides, and who owns keeping the records current.

## D13. Enterprise integrations are future work; the record schema is the contract
Why: the build stays small enough to finish in January, while every record type already uses the shared fields a real source would map onto. First in line: Jira for work tracking, ServiceNow for risks and incidents, Splunk for monitoring, and Teams or Webex alerts when a gate fails, because they are the most common in enterprise delivery. The full list is in the README. Given up: a live connection to any real system in this version.

## D14. No gate evidence is never treated as a pass
Why: a dashboard that stays green because a check never ran is the most dangerous kind of green. Once the Model Evaluation gate is due, a missing result, or one older than 14 days (`gate_max_age_days`, one sprint), blocks the milestone and turns the launch red, with its own reason and next action so nobody mistakes it for a model failure. Before the due date, a missing result is only "pending". Given up: a launch can show red while the model is in fact fine, until someone sends fresh evidence. That is the intended trade.
