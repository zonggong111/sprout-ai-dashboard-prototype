# AI Answerability & Quality Insights — six-panel handover

The page contains six panels: answerability; topic demand / gap volume / rate; question evidence; failure reasons; one three-criterion performance trend; and Judge/Human review process. Other Main and Beta analytical functions are unchanged.

## Reporting and source rules

The date window defines a **question-date cohort**, not ingestion time. Trends bucket the same question dates so all panels describe the same population. Only the latest evaluation revision available by the selected end date is included. The default is the latest three calendar months ending at the latest available question **or evaluation** date. A later review can therefore advance the default without a new question. Daily, Monday-start weekly and monthly charts use total failures / total valid Pass-or-Fail evaluations, never averages of daily percentages. Gaps and empty denominators remain N/A.

One evaluation source and rubric are selected for performance/reasons. Outcomes remain question/log classifications; review-process counts explicitly join Judge and sampled Human, independent of that rate-source selection. There is no All-sources performance rate that would mix repeated Judge/Human decisions. Before/after comparisons use independently selected windows, one source/rubric and shared agent–criterion pairs. Case mix, environments and sampling may differ, and differences are not causal evidence of an LLM refinement.

Outcome taxonomy is illustrative. A valid guardrail refusal is not a failure or a knowledge gap. Knowledge-gap rate has a separate `gap_eligible` denominator: only questions with an illustrative known gap classification qualify. Topic demand still includes all questions. The outcome slicer is intentionally excluded from the topic rate's numerator/denominator; otherwise selecting gaps would manufacture a 100% rate. Actual production classification, source fields, mappings and AIGWC thresholds are TBC.

Review coverage is distinct questions with any valid Judge criterion / eligible questions, not complete three-criterion coverage. A Judge-flagged question is pending while any failed criterion lacks a valid Human decision. Lead results are retained separately and never substituted into Human agreement. Agreement/discrepancy denominators are valid paired **criteria**, matched by question unit, agent, criterion and rubric; they are not full-population question counts. A Human failure verdict does not confirm an LLM-suggested cause; explicit Human reason coding is required.

## Synthetic fixtures and preserved evidence

`src/answerability_model.py` generates stable daily fictional records and adapts the original 40 **synthetic** Beta question/response records. The generated rubric is `mock-v1`; the original fixture is separately selectable as `judge-v2`. The original questions, AI responses, raw outcomes, Judge decisions and independent Human/Lead decisions are retained. Legacy assessment dates were not supplied: their question dates are used only as explicitly illustrative assessment dates. Legacy knowledge-gap attribution is unverified, so its gap numerator/rate is N/A, not zero and not a conversion of candidate flags into confirmed gaps.

The generated seed ends 4 December 2026; it does not silently shift historical IDs when the clock changes. Optional local append fixtures can extend the dataset and dates without changing chart code. No real workbooks, confidential source extracts or upload controls are used.

## Appendable schema and de-duplication

- Question grain: unique `unit_id`, with `conversation_id`, `service_date`, assigned `agent`, `phase`, `environment`, `beta_round`, `topic`, original `question`, `ai_response`, `outcome`, `raw_outcome`, `eligible`, `gap_eligible`, `outcome_source`, planned `criteria_version`, `cause_tags` and `record_origin`.
- Evaluation event grain: `evaluation_id`, `unit_id`, `agent`, `criterion`, `source`, `version`, `evaluation_date`, `revision`, `result`, preserved `raw_result` and `reason`.
- Normalize date/revision types before collapsing exact replays. Reject conflicting unit records, evaluation IDs or same-key/date/revision records. Select one latest record per unit + agent + criterion + source + version as of the window end. Missing, N/A and Not Reviewed are not valid binary evaluations.
- This prototype assigns one agent/response per unit. Multiple responses or assigned agents require distinct evaluation-unit IDs; a broader multi-agent attribution bridge remains TBC.
- Configure `ANSWERABILITY_MOCK_UNITS` / `ANSWERABILITY_MOCK_EVALUATIONS` only for approved local synthetic CSV append tests, with the exact generated schema. Added IDs must start `MOCK-`; questions and responses must be explicitly synthetic. Date fields are ISO calendar dates; timezone conversion, production refresh cadence, ownership and ingestion mechanism are not implemented or approved.

## Native Power BI implementation

Use a question fact, append-only evaluation fact, and shared Date/Agent/Environment/Rubric dimensions. Model latest-as-of snapshots upstream or explicitly in measures; do not join all revisions and sum them. Use slicers, a line chart, conditional-format matrices, tables, native drillthrough and bookmark-style detail tabs. The original agent heatmap is in Agent details. Main panels never open modal overlays. Full question/response inspection uses a dedicated detail page with an internal scroll area. Source and denominator definitions are in the page's Metric Dictionary.

## Verification limits

Model tests cover weighted rates, revisions/as-of cutoffs, conflicting records, idempotent replays, append-aware dates, known-classification denominators, source/rubric comparability, paired review and preservation of original synthetic evidence. Browser tests inspect all eight pages at 1440×810 and 1366×768, all six panels, aggregation, topic/outcome/agent filters, independent windows, heatmap/case drillthrough, review discrepancy views and the dictionary. Standard fonts and layout are checked on Mac Chrome; actual Windows/Edge and Power BI Desktop execution are unavailable. No production mappings, performance conclusions or confirmed gap/cause taxonomy are claimed.
