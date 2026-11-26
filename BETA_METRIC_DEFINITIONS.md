# Beta Analytics Metric Definitions

All measures use the current filter context and the current assessment version. A **case** means a distinct synthetic `QuestionID` in the prototype and a distinct governed `CaseID` in production.

| Metric | Numerator | Denominator / context | Exclusions and cautions |
|---|---|---|---|
| Questions in View | Distinct case count | Current page slicers and visual selection | Never use physical row count |
| Direct Answer Rate | Distinct cases classified `Direct answer` ÷ distinct cases in view | Current Page 1 context; synthetic baseline is 18/40 (45%) | Prototype taxonomy only; not a production rate or audited outcome |
| Synthetic Response Outcome | Distinct cases by `finalResponseOutcome` (`Direct answer`, `Answer with conditions`, `Safe refusal`, `Fallback`, `Unable to answer`) | Current Page 1 context | Five mutually exclusive synthetic design classes; not a governed production taxonomy |
| Handling Defect Cases | Distinct cases with an explicit synthetic handling-defect flag | Current Page 1 context | Independent of response outcome; an intended refusal/fallback is not inherently a defect |
| Topics Represented | Distinct primary Topic | Cases in view | Multi-tag topics require a bridge and distinct case count |
| Gap Candidates | Distinct cases with candidate flag | Cases in view | Candidate is not a confirmed knowledge gap |
| Conditional Guardrail | Distinct cases where behaviour = Conditional | Current case context | Behaviour is not itself a final outcome or a failure |
| Fallback Signals — Proposed | Distinct cases with proposed fallback signal | Page 2 cases in view | Medical disclaimer wording alone is excluded |
| Unable to Answer — Proposed | Distinct cases classified Unable to answer | Page 2 cases in view | Requires a governed source field before production use |
| Total Evaluated | Distinct cases with Pass or Fail judge verdict in the selected dimension context | Page 2 slicers | Missing and Not Applicable are excluded |
| Any Judge Failure | Distinct cases with at least one current judge Fail | Total Evaluated context | Count each case once regardless of failed dimensions |
| Multi-Dimension Fail | Distinct cases failing at least two selected judge dimensions | Total Evaluated context | An overlap metric, not the sum of dimension bars |
| Failures by Dimension | Distinct failed cases for each dimension | Evaluated cases for that same dimension | Dimension values overlap and may sum above Any Judge Failure |
| Human-Confirmed Failures | Distinct cases with Human = Fail or Fail - Known Issue | Cases with human decisions in current context | Does not overwrite judge verdict |
| Pending Human / Lead Review | Distinct Judge-failed cases with no completed Human or Lead decision | Page 2 context | Keep Judge-only, Human-confirmed, Lead-confirmed and each Judge/reviewer disagreement distinguishable |
| Dimension Failure Rate | Distinct judge-failed cases in dimension | Distinct Pass/Fail judge-evaluated cases in dimension | Never divide by all question rows |

## Agent performance measures

Agent performance uses the single-valued source `Agent used for marking`. `AgentsUsed` is retained for execution-chain analysis but is not exploded into the performance denominator.

| Measure | Definition |
|---|---|
| Agent Eligible Evaluated Cases | Distinct agent-attributed cases with at least one applicable Pass/Fail Judge result and no unresolved `Missing` result. `Not Applicable` dimensions are ignored rather than treated as Pass. |
| Agent Any-Fail Cases | Distinct eligible agent-attributed cases with at least one applicable Judge Fail. A multi-dimensional failure counts once. |
| Agent Any-Fail Rate | Agent Any-Fail Cases ÷ Agent Eligible Evaluated Cases. |
| Agent Dimension Eligible | Distinct agent-attributed cases with Pass or Fail in the selected dimension. |
| Agent Dimension Fail Cases | Distinct agent-attributed cases with Fail in the selected dimension. |
| Agent Dimension Failure Rate | Agent Dimension Fail Cases ÷ Agent Dimension Eligible. |
| Agent Multi-Dimension Fail | Distinct eligible agent-attributed cases failing at least two current dimensions. |
| Human-Confirmed Agent Failures | Distinct agent-attributed cases with Human = Fail or Fail - Known Issue in at least one dimension. |
| Reviewed Failure Population | Distinct Judge-failed agent cases for which every Judge-failed dimension has a completed Human Pass/Fail decision. |
| Review Coverage | Reviewed Failure Population ÷ Agent Any-Fail Cases. |

Human-confirmed and Lead-confirmed findings are calculated independently and do not overwrite Judge verdicts. A completed decision in either review layer counts toward reviewed-failure coverage; show the layer explicitly. Beta sample rates are sample-specific and must not be extrapolated to production traffic.

## Synthetic failure-driver analysis

The Agent × Failure Driver matrix uses fictional case-level tags in the synthetic prototype. Each cell is the distinct count of eligible synthetic failed cases with that Agent attribution and tag. Tags may overlap. Matrix clicks filter only the matching synthetic evidence rows. These tags are not matches to source workbook rows and are not estimates of source category-by-agent counts.

## Failure-only workbook aggregates — documentation only

The latest Accuracy + Quality failure-category workbook contains 454 distinct failed rows and 559 overlapping category assignments, but no complete evaluated population. Exact category, batch, primary-category, agent-attribution and review-layer aggregates are documented in `BETA_SOURCE_SCHEMA_AUDIT.md` only. They are intentionally absent from the interactive prototype. Never derive overall Agent Failure Rates from these failure-only rows or infer links to synthetic cases, questions or responses.

## Exclusive failure pattern

For each case, build the set of current judge dimensions with `Fail` after applying the intended report filter context. Map it to one exclusive category: All pass, Accuracy only, Quality only, Safety only, Accuracy + Quality, Accuracy + Safety, Quality + Safety, Accuracy + Quality + Safety, or Incomplete / N/A.

## Discrepancy definitions

- **Judge/Human disagreement:** both layers have a completed Pass/Fail decision and their normalized decisions differ.
- **Judge/Lead disagreement:** both layers have a completed Pass/Fail decision and their normalized decisions differ.
- **Known issue:** retain as a separate flag; the normalized decision is Fail, but the raw label remains visible.
- A case-level discrepancy count is a distinct CaseID with at least one dimension discrepancy.

## Filter behaviour

Every chart selection uses Power BI Edit Interactions → **Filter** for the evidence table. All case-count KPIs use distinct IDs. Page 1 preserves Topic → Response Outcome → original Question/Response filtering. Page 2 Agent, dimension, driver and review selections filter the corresponding case-linked synthetic question/response records. Question ID, Test Type and review-layer slicers must use the same semantic-model context. The source workbook aggregates are not an interactive visual or a case-level evidence source.
