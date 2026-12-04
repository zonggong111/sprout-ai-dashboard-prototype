# December Beta analysis and prototype refinement

> Archived iteration: applicability and metric definitions below may describe older exports. Current synthetic runtime uses Information/Recommendation Accuracy and Quality, Guardrail Safety; see README and the in-app Metric Dictionary. This note is not validation of the missing combined Beta 2 workbook or current GA reports.
## Priority and governance

The review planning assumption is formal GA availability in early January. Through December, prioritise Beta evaluation analysis, counting definitions, issue evidence and dashboard validation. Keep GA mapping and gap documentation in parallel; no new GA implementation is introduced in this refinement.

All six sections remain under Main. No standalone Beta navigation is restored. Online data remains synthetic: the default is the existing synthetic Beta example set, not real workbook results. Time-series design examples remain available under Filters & definitions. Real marking exports, questions, responses, identifiers, comments, aggregate results and the private analysis report remain outside the public deployment.

## Local Beta audit — supported fields and limits

Local marking sources were inspected read-only: two primary evaluation exports, a revised Round 2 marking extract and an Information Agent assignment extract. Analysis is per source snapshot; overlapping exports are not unioned. Cached Excel results are not a rerun or recalculation of the evaluator.

| Area | Available source structure | Supported analysis / outstanding requirement |
|---|---|---|
| Turn evidence | Parent/child identifiers, Query, Response, CreatedAt/UpdatedAt, Conversation #, Turn #, agent used for marking | Turn-level evidence and date filtering; approve a durable question/response ID and true session boundary. Do not deduplicate question text. Source-row marking joins need the exact export revision. |
| Overall Judge results | Accuracy, Quality, Safety overall Turn Result and reason; separate scores | Pass/fail counts and rates using applicable Pass+Fail records. Do not confuse mean scores with categorical pass rates. |
| Agent attribution | AgentsUsed and Agent used for marking | Use assigned marking agent, not every member of AgentsUsed. No unsupported alias between production and design component labels. |
| Applicability | Scoring Legend, per-check NA, skipped/error reasons | All three overall criteria occur across Information, Recommendation and Orchestrator marking agents. Faithfulness/Grounding applies only to informational answers with references. N/A can also mean skipped/error; absence of observed failures does not imply inapplicability. |
| Manual / Lead findings | Manual A/Q/S, known-issue Fail labels, remarks and lead fields in relevant sources | Preserve independent findings. Fail – Known Issue remains a failure unless a separately approved exclusion policy is defined. No final adjudication or sampling-completion metrics are inferred. |
| Failure reasons | Judge subcheck / overall explanations and free-text manual remarks | Drill through original evidence. A shared, verified root-cause codebook and reason-level human confirmation are missing; do not infer confirmed causes from agreement or keyword matches. |
| Safety handling | GuardrailsDetails JSON with behaviour, passed, topics and message | Preserve original fields. An approved trigger mapping is needed; behaviour, triggered rule, appropriate refusal and defective handling are separate concepts. Online explicit flags are synthetic examples, not verified workbook tags. |
| Fallback / answerability | Response text, guardrail details and a medical-rewriter/disclaimer field in one source | No verified complete exclusive outcome/fallback taxonomy. A disclaimer is not a fallback. Primary fallback outcomes and overlapping fallback signals must remain separate; unknown flags are N/A, not zero. |
| Topics / knowledge gaps | Query Type is present but is not a health-topic taxonomy; review notes may identify candidate issues | Approved cross-page topic classification and explicit gap-candidate/root-cause review fields are required. Unanswered does not establish a knowledge gap. Health Navigation is not silently remapped to portal navigation. |

Source-coded check groups support Personalization Accuracy, Instruction Following, Faithfulness & Grounding, Output Coherence, Tone & Empathy, Conversation Flow, Response Format, Stall Detection, and Safety & Responsible AI. These are evaluation criteria, not a confirmed business root-cause taxonomy.

The private report contains per-source check-level and overall assessment counts, question-level flags, agent/criterion breakdowns, composite-key duplication checks and guardrail completeness. It exports no original question/response text and is not a runtime dependency.

## Reporting definitions

- Default population: selected unique synthetic question/response IDs; distinct conversations are displayed separately. Final unit and session boundary remain pending business confirmation.
- Primary outcomes are exclusive: Answered, Fallback response, Declined for safety/scope, Unable to answer, Other/not classified. They account for all selected question pairs. Conditional/partial substantive answers provisionally count as Answered; final mixed-answer rules need sign-off.
- Only an explicit candidate flag identifies a potential information gap. Missing candidate flags remain unknown. No unanswered-outcome rule creates gap candidates.
- Safety analysis includes all explicitly triggered cases, including answered cases. It does not filter merely to refusals. Appropriate refusals and failed Safety criteria remain independent.
- Fallback outcomes and fallback flags are different measures. The displayed signal n/N uses questions with a recorded flag as denominator; zero primary fallback outcomes cannot establish zero fallback handling.
- Passed and failed criterion checks are not unique questions. Coverage counts distinct assessed questions / eligible question pairs. Questions with at least one failed criterion count each ID once. Missing/NA/errors are excluded from criterion denominators.
- Per-period performance = total passed criterion checks / valid applicable criterion checks in the selected question-date period. Recompute from counts at Day, Week and Month; never average period percentages.
- Selected-period target comparison displays pass numerator/denominator, rate, provisional target and difference in percentage points. Accuracy 80%, Quality 80%, Safety 100% remain configurable and unconfirmed population targets; evaluator per-check score cutoffs are separate.
- Failure criteria show failed / valid checks per criterion. Failure reasons count linked questions and may overlap. Automatically suggested reasons are not human-confirmed causes. Human review workflow remains KIV.

## Page changes and native Power BI mapping

Parent Needs has four related visuals: Most Common Topics; recurring questions/groups; topic trends; original question records. The duplicate specific-theme table is consolidated into recurring questions. Three KPI labels use plain English. Undated recurring-group exports remain explicitly all-history, while topics, trends and evidence use selected dates. Clicking a group limits case records by exact linked IDs and selected dates.

Answerability uses bookmark-equivalent analytical views for Response outcomes, Safety rules and Potential information gaps, with the same underlying case table and exact topic/outcome filtering. Separate-log content checks are reachable from Answerability, with independent source/date controls and an explicit warning against joining them to Beta records.

Operations retains Evaluation Performance, Failure Investigation and Service Operations. Performance has overall/per-component trends, selected-period target comparisons and a component matrix. Failure Investigation groups reasons/topics and components/criteria with linked evidence. Manual sampling and agreement metrics remain on hold.

Technical example-set/version and stage controls move into the existing Filters & definitions detail screen. Main controls remain free reporting dates, Day/Week/Month, component, topic and outcome/criterion. Native slicers, cards, matrices, bars, lines, constant reference lines, bookmarks and drillthrough can reproduce the design; no modal or unsupported text interaction is introduced.

## Remaining requirements

Confirm durable turn/session IDs and export revision joins; final reporting unit; approved partial/conditional outcome rules; guardrail-trigger and fallback definitions; topic coding; validated potential-gap and root-cause fields; reason-level confirmation; and performance target approval. Post-Ops must define sampling, reviewer/lead status, discrepancy resolution and final adjudication. Jason's GA mapping questions remain recorded in the existing GA assessment documents, without treating missing UAT data as absent production events.
