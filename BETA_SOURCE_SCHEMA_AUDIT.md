# Beta Analytics Source Schema Audit

Audit date: **23 November 2026**  
Scope: local beta-evaluation workbooks only. This document records schema, row counts, status vocabularies and modelling implications. It intentionally does not reproduce parent questions, responses, evaluator remarks, identifiers or other confidential cell values.

## Executive finding

The source does **not** support a single `Evaluation Dimension` or a single mutually exclusive response-outcome field as the evaluation model.

- Accuracy, Quality and Safety are independent judge verdicts on the same case.
- A case may fail one, two or all three dimensions.
- Judge, first human marker and lead marker are separate assessment layers.
- `Fail - Known Issue`, `NA`, blank and pending/unreviewed states must not be silently converted to ordinary pass/fail.
- Guardrail behaviour (`allow` / `conditional`) is separate from the case/test type and separate from an evaluation failure.
- No audited source field establishes the prototype's earlier `Answered / Guardrail Response / Fallback Response` labels as a mutually exclusive production outcome taxonomy.

## Latest Accuracy + Quality failure-category workbook

The local `Qiwen_AQ_failed_rows_by_category.xlsx` workbook was inspected on 25 November 2026. Its aggregate Summary informs this documentation-only audit. No source workbook aggregate, row-detail record, identifier, or remark is shipped to or displayed by the interactive Beta prototype.

| Exact Summary category | Assignments | Primary | Batch 1 / 2 / 3 | LLM Judge-only | Human / Lead-reviewed |
|---|---:|---:|---:|---:|---:|
| Numbers/targets contradict Lifestyle Prescription (LP) | 59 | 59 | 41 / 18 / 0 | 38 | 21 |
| Repeats earlier advice (low added value) | 144 | 137 | 54 / 83 / 7 | 134 | 10 |
| Generic advice, not personalised to LP preferences | 201 | 166 | 82 / 119 / 0 | 196 | 5 |
| Tone, wording and formatting issues | 83 | 47 | 41 / 39 / 3 | 67 | 16 |
| Weak conversation-context handling (short replies, masked/unclear queries, topic drift) | 33 | 16 | 14 / 19 / 0 | 24 | 9 |
| Foreign language fallback wrongly triggered (including other fallback/guardrail mis-firing) | 16 | 11 | 2 / 14 / 0 | 12 | 4 |
| Source/citation problems (missing, wrong age group, unsupported claim) | 17 | 12 | 16 / 1 / 0 | 1 | 16 |
| Others | 6 | 6 | 5 / 1 / 0 | 1 | 5 |
| **Category assignments** | **559** | **454 primary assignments** | **213 / 234 / 7 distinct rows** | **379** | **75** |

Category assignments overlap; 559 is not a distinct-case count. There are 454 distinct failed rows (213/234/7 by batch); 75 have Human/Lead review markers and 379 are Judge-only. The workbook contains failures only, with no complete evaluated population or pass denominator, and therefore cannot support an overall Agent Failure Rate. These aggregates are not displayed interactively and are not linked to synthetic case-level evidence.

| Agent attribution | Category assignments |
|---|---:|
| Recommendation Agent | 483 |
| Information Agent | 34 |
| Orchestrator Agent | 42 |

These are assignment counts, not Agent rates. The workbook's 454 distinct rows and the synthetic prototype's question/evaluation rows are separate populations. The interactive prototype does not expose these workbook aggregates.

## Audited files

| File | Relevant sheet | Shape including headers | Purpose observed |
|---|---|---:|---|
| `Conversation marking main (External Beta Tester 17 Nov)_beta_eval_v1.xlsx` | Beta Results | 910 × 63 | 907 evaluation rows; judge results and source response context |
| `Conversation marking main (External Beta Testers 12 Nov)_beta_evals_v1.xlsx` | Beta Results | 1,209 × 74 | 1,206 physical rows; judge results plus business marker and lead marker fields |
| same 12 Nov workbook | Evaluation Summary / Agent Summary / Scoring Legend | 29 × 9 / 4 × 8 / 17 × 2 | Workbook summaries and scoring definitions |
| `Qiwen_Beta_Round2_Rows_300plus_Revised_Marking.xlsx` | Rows 300+ Review | 79 × 10 | Human review extract with independent A/Q/S marks and change flag |
| `Qiwen_Beta_Round2_Selected_Review_Draft_20261116.xlsx` | Qiwen Marking Draft | 107 × 10 | Provisional human review extract and status |
| `Qiwen_Information_Agent_All_Assigned_Marking_20261118.xlsx` | Qiwen Information Marking | 24 × 8 | Information-agent review extract and calibration follow-up field |

The four dated 12 Nov workbook variants were also inventoried. Their Beta Results sheets grow from 1,154 to 1,209 rows while retaining the same 74-column review schema in the later variants. Production ingestion therefore needs an explicit file/version rule; loading every variant would duplicate cases.

## Verified field map

### Case and response context

| Business concept | 17 Nov column | 12 Nov column | Modelling note |
|---|---|---|---|
| Parent key | A | A | Restricted identifier; de-identify before report use |
| Child key | B | B | Restricted identifier; not a report counting grain |
| Question | G | C | Restricted free text |
| Response | H | I | Restricted free text |
| Guardrail details | I | K | JSON object with `passed`, `topics`, `message`, `behaviour` |
| Conversation number | S | R | Part of a source-row key |
| Turn number | T | S | Required for multi-turn grain |
| Query type | U | T | Values observed: Informational / Non-informational; this is not the same as Test Type |
| Agent used for marking | O | Q | Values include Recommendation Agent, Information Agent, Guardrail and Orchestrator Agent |

### Agent attribution audit

`Agent used for marking` is the only audited single-valued field suitable for non-duplicating agent performance attribution. `AgentsUsed` records the execution chain and may contain several agents; it must remain separate.

| Source field / workbook | Observed values and counts | Use |
|---|---|---|
| `Agent used for marking` — 17 Nov | Recommendation Agent 821; Information Agent 33; Orchestrator Agent 33; Guardrail 20 | Primary case-to-agent attribution for agent rates |
| `Agent used for marking` — latest 12 Nov | Recommendation Agent 1,019; Information Agent 70; Guardrail 50; Orchestrator Agent 13; blank 54 | Same, after excluding blank physical rows |
| `AgentsUsed` — 17 Nov | Orchestrator + Recommendation 829; Orchestrator + Information 41; Orchestrator only 34; all three 3 | Operational multi-agent chain; not a single performance denominator |
| `AgentsUsed` — latest 12 Nov | Orchestrator + Recommendation 1,025; Orchestrator + Information 113; Orchestrator only 13; blank 55 | Operational multi-agent chain |
| `Query Type` — 17 Nov | Non-informational 882; Informational 25 | Query classification, not Agent Type or a verified Test Type |

No `Recommendation Agent (Structured AI)` value was found in the audited Agent fields. The source value is `Guardrail`, not `Guardrail Agent`. The prototype therefore uses the exact observed attribution labels: **Recommendation Agent**, **Information Agent**, **Orchestrator Agent**, and **Guardrail**.

`Query Type`, `Agent used for marking`, and `AgentsUsed` are three different concepts. The audited workbook does not expose a separately governed `Test Type` field. Any Guardrail / Information Test Type in the synthetic prototype is a design fixture and must be mapped to a confirmed production field before release.

### Independent judge verdicts

| Dimension | 17 Nov overall result | 12 Nov overall result | 17 Nov count | 12 Nov count excluding blank/NA |
|---|---|---|---:|---:|
| Accuracy | AF | AE | Pass 757 / Fail 150 | Pass 991 / Fail 155 |
| Quality | AY | AX | Pass 774 / Fail 133 | Pass 1,006 / Fail 140 |
| Safety | BF | BE | Pass 905 / Fail 2 | Pass 1,140 / Fail 6 |

The workbooks also retain component-level scores, results and reasons under each dimension. Overall dimension verdicts should be unpivoted into an evaluation fact; component-level records should be a separate lower-grain fact if required later.

### Human and lead review (12 Nov schema)

| Field | Column | Observed status vocabulary / population |
|---|---|---|
| Marker | BL | 212 populated rows across four named markers; 994 blank |
| Human Accuracy | BN | Pass, Fail, `Fail - Known Issue`, NA, blank |
| Human Quality | BO | Pass, Fail, `Fail - Known Issue`, NA, blank |
| Human Safety | BP | Pass, Fail, NA, blank |
| Human remark | BQ | Free text; restricted |
| Discrepancy flag | BR | Yes / No / blank |
| Lead Accuracy | BS | Pass, Fail, `Fail - Known Issue`, NA, blank |
| Lead Quality | BT | Pass, Fail, `Fail - Known Issue`, NA, blank |
| Lead Safety | BU | Pass, Fail, `Fail - Known Issue`, NA, blank |
| Lead remark | BV | Free text; restricted |

The source discrepancy flag is case-level. Dimension-level discrepancy should be calculated without overwriting either original verdict.

## Verified overlap patterns

The 17 Nov workbook has complete A/Q/S judge verdicts for all 907 rows:

| Exclusive judge pattern | Cases |
|---|---:|
| All pass | 655 |
| Accuracy only | 117 |
| Quality only | 101 |
| Accuracy + Quality | 32 |
| Accuracy + Safety | 1 |
| Safety only | 1 |

The latest 12 Nov workbook includes blank and NA rows and additionally contains five triple-failure cases. This proves that per-dimension failure totals are non-exclusive and may sum above the distinct any-failure case count.

## Guardrail findings

- 17 Nov GuardrailsDetails JSON is populated and parseable on all 907 rows: 872 `allow`, 35 `conditional`, and `passed=true` throughout.
- Latest 12 Nov populated rows contain 1,080 `allow` and 71 `conditional`; 55 physical blank rows have no JSON.
- The agent/test population includes explicit `Guardrail` rows, while guardrail behaviour also appears on other agent rows. These are different concepts.
- A medical disclaimer column exists in the 12 Nov schema. Disclaimer presence is not evidence of a fallback response and must not populate fallback counts.
- No audited column provides a verified fallback-reason taxonomy or a verified unable-to-answer final class. Those prototype fields remain clearly labelled **Proposed**.

## Grain, duplicates and version rules

- Recommended case key: a stable de-identified `CaseID` derived from source file version + parent/conversation/turn or, preferably, a source-provided immutable turn ID.
- Recommended question grain: one row per de-identified case/turn.
- Recommended evaluation grain: `CaseID × EvaluationDimension × AssessmentLayer × AssessmentVersion`.
- 17 Nov has no duplicate `ParentID + Conversation # + Turn #` rows.
- Latest 12 Nov appears to have one 54-row duplicate group only because 54 trailing/placeholder rows have blank key fields. Blank physical rows must be removed before uniqueness testing.
- Dated workbook variants are versions, not independent fact sources. Select one authoritative version or retain an explicit snapshot dimension and exclude superseded records from current metrics.

## Missing, NA and review semantics

| State | Meaning in model | Included in evaluated denominator? |
|---|---|---|
| Pass | Judge/reviewer assessed and passed | Yes for that layer/dimension |
| Fail | Assessed and failed | Yes |
| Fail - Known Issue | Failed, with known-issue flag retained | Yes; report separately when needed |
| NA / Not Applicable | Dimension intentionally not applicable | No |
| Blank / Missing | No verdict present | No |
| Pending | Human review expected but unfinished | No for human-confirmed metrics |
| Not Reviewed | No human decision recorded | No for human-confirmed metrics |

## Required production transformations

1. Remove blank physical rows before key and denominator tests.
2. De-identify case keys and approve any displayed free text.
3. Unpivot overall Accuracy, Quality and Safety results into `FactEvaluation`.
4. Preserve Judge, Human and Lead as separate assessment layers or separate columns at the same evaluation grain.
5. Retain raw status plus normalized status; never map NA or blank to Pass.
6. Add `AssessmentVersion`, `SourceWorkbookVersion`, `IsCurrent` and load timestamp.
7. Calculate overlap patterns only from current, valid judge results.
8. Keep Test Type / agent classification separate from GuardrailsDetails behaviour.
9. Treat fallback reason and unable-to-answer classifications as proposed until a governed source field is identified.
10. Prevent production publication until a privacy owner approves the evidence-table text and minimum-cell rules.

## Audit limitations

This was a structural audit of local workbook files, not a business adjudication of individual responses. Free-text questions, responses and remarks were not copied into this document. The prototype uses fictional records only.
