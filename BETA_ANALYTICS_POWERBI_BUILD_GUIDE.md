# Beta Analytics — Native Power BI Build Guide

This guide translates the two-page synthetic prototype into a native Power BI report. Read these companion specifications first:

- `BETA_SOURCE_SCHEMA_AUDIT.md` — verified workbook fields, status values and overlap evidence
- `BETA_METRIC_DEFINITIONS.md` — numerators, denominators, missing/NA and discrepancy rules
- `BETA_POWERBI_DATA_MODEL.md` — production star schema and Power Query outline
- `BETA_POWERBI_COMPONENT_PARITY_AUDIT.md` — native visual mapping and exclusions

> Validation status — 23 November 2026: Power BI Desktop is not installed in this environment. Browser testing verifies the synthetic design logic, not Power BI runtime behaviour. Complete the Desktop acceptance checklist before release.

## 1. Design contract

- Custom 1440 × 810 px canvas (16:9), `#F5F7F9` page background.
- Dark navy `#18364F` sidebar, white visuals, 1 px `#D8E1E7` borders, square corners and no shadows.
- Segoe UI; page title 26 px, primary visual title 16 px, secondary visual title 14 px, table values 12.5–13 px and table headers 12 px.
- Restrained palette: navy `#24476A`, teal `#238F8A`, blue `#5F83A4`, warning `#D49A35`, failure `#B95F5C`, reset yellow `#F2C94C`.
- Keep **MOCK DATA — FOR DESIGN REVIEW** visible on all pages.
- Import `beta_testing/powerbi-theme.json` as a starting theme.
- Use native Cards, Slicers, Bar charts, 100% stacked bar, Matrix, Table, Buttons, Page Navigator, Bookmarks and Drillthrough only.
- The browser prototype is desktop-first: below the 1440 px reference width it scales the complete canvas uniformly. This preserves the report aspect ratio, not mobile readability; a separate Power BI mobile layout is not part of this design.

## 2. Shared geometry

Coordinates are report-canvas pixels.

| Object | X | Y | W | H |
|---|---:|---:|---:|---:|
| Sidebar | 16 | 16 | 174 | 778 |
| Brand | 28 | 28 | 150 | 42 |
| Page Navigator | 28 | 91 | 150 | 112 |
| Shared/page slicers | 28 | 230 | 150 | 300–354 total |
| Clear All Filters | 28 | 707 | 150 | 38 |
| Page title | 206 | 16 | 920 | 66 |
| Mock-data notice | 1188 | 16 | 236 | 47 |
| KPI row | 206 | 94 | 1218 | 78 |
| Primary analysis row | 206 | 185 | 1218 | 196 |
| Secondary analysis row | 206 | 393 | 1218 | 145 |
| Evidence table | 206 | 550 | 1218 | 244 |

The evidence table remains visible on every page. Do not cover it with an overlay or substitute a tooltip/modal for case evidence.

## 3. Semantic model contract

Use one row per case in `DimCase` and one row per `CaseID × Dimension × AssessmentVersion` in `FactEvaluation`. Accuracy, Quality and Safety are independent. Default measures filter `IsCurrent = TRUE()` and count distinct CaseID.

Agent performance uses the single-valued source `Agent used for marking`, related from `DimAgent` to `DimCase`. Preserve `AgentsUsed` in a separate Case × Agent bridge for operational chain analysis; do not explode it into the primary performance denominator. The audited labels are Recommendation Agent, Information Agent, Orchestrator Agent and Guardrail.

Judge, Human and Lead results remain separate. `Fail - Known Issue` normalizes to Fail only for inclusion in a failure count and retains its raw label and known-issue flag. Missing and Not Applicable are excluded from evaluated denominators.

Test Type (Guardrail vs Information) is a case field. Guardrail behaviour (Allow vs Conditional) is a guardrail event/result field. A legitimate guardrail response is not automatically a failure, and a guardrail test may still fail handling.

Fallback Reason and Unable-to-Answer Class remain labelled **Proposed** until governed production fields are confirmed. Medical disclaimer wording does not create a fallback signal.

## 4. Page 01 — Parent Needs & Answerability

### Slicers

Child Age Group, Beta Round, Topic, Response Outcome, Specific Theme, Proposed Fallback / Handling Reason and Question ID.

### KPIs

1. Questions in View — distinct CaseID.
2. Direct Answer Rate — synthetic cases with `finalResponseOutcome = Direct answer` ÷ Questions in View; synthetic baseline 18/40 (45%), not a production rate.
3. Handling Defects — distinct cases with an explicit handling-defect evaluation flag; this is separate from response outcome.
4. Potential Gap Candidates — candidate flag only; never label as a confirmed gap.

### Visuals

| Position | Native visual | Fields | Interaction |
|---|---|---|---|
| Left | Clustered bar | Y Topic; X Cases in View; descending | Topic selection filters the remaining analysis and evidence |
| Centre | 100% stacked bar | Axis optional single category; Legend synthetic final-response class (`Direct answer`, `Answer with conditions`, `Safe refusal`, `Fallback`, `Unable to answer`); Values distinct cases | Segment selection filters evidence; keep handling defects in a separate field |
| Right | Matrix | Rows Topic; Columns synthetic response class; Values distinct cases | Cell selection filters the evidence table; validate native interaction in Desktop |
| Secondary left | Matrix | Rows Specific Theme; Values Questions and Potential Gap Candidates; conditional data bars | Row filters evidence |
| Secondary centre | Matrix | Rows Child Age Group; Columns top Topics; Values distinct cases | Cell selection filters evidence only if reliable; paired slicers are the fallback |

Evidence fields: Parent Question, AI Response, Topic, Specific Theme, synthetic final-response class, Handling Defect status, Guardrail Handling Result, Potential Gap Theme and CaseID. Preserve Topic → Outcome → Original Question/Response filtering. Selecting an outcome filters topic and supporting visuals, KPIs and evidence; selecting a Topic or Specific Theme filters the corresponding outcomes and supporting views. Keep handling defects independent of response outcome.

### Why there is no donut in the current design

The source audit did not find a governed, complete, mutually exclusive final-response-outcome field. The browser fixture's five-class `finalResponseOutcome` is a synthetic design classification; it is not a production taxonomy or a source-derived result. The current target uses a native 100% stacked bar explicitly labelled **Synthetic**. Do not relabel fallback or safe-refusal cases as unanswered without a governed rule. Handling defects and Judge failures are separate dimensions and must never be mixed into the response-outcome legend.

## 5. Page 02 — Agent Performance & Failure Insights

### Slicers

Child Age Group, Beta Round, Test Type, Review Layer, Failure Pattern, Specific Failing Subtopic and Question ID.

### KPIs

1. Eligible Evaluated Cases — at least one applicable Judge Pass/Fail and no unresolved Missing result.
2. Any-Dimension Judge Failure Rate — Any-Dimension Fail ÷ Eligible Evaluated Cases; display failed/eligible n/N.
3. Multi-Dimension Failure Cases — distinct cases failing at least two dimensions.
4. Human-Confirmed Failures — distinct human-confirmed cases; show Review Coverage and reviewed/failure n/N in supporting text.

### Visuals

| Position | Native visual | Fields | Interaction |
|---|---|---|---|
| Primary left — dominant | Clustered bar | Y Agent; X Agent Any-Fail Rate; labels show percentage and failed/eligible n/N | Agent selection filters the dimension matrix, driver matrix, review comparison and evidence |
| Primary right | Matrix | Rows Agent; Columns Accuracy/Quality/Safety; Values Agent Dimension Failure Rate with failed/eligible n/N | Cell filters evidence to Agent + failed Dimension |
| Secondary left — wider | Matrix | Rows synthetic Failure Driver; Columns Agent; Values distinct failed synthetic cases | Driver or cell filters matching synthetic cases only; driver tags may overlap |
| Secondary right | Compact Matrix | Rows Judge-flagged failure, Human-confirmed, Judge/Human disagreement, Judge/Lead disagreement, Lead-confirmed and Pending review; Values distinct cases | Row filters the corresponding synthetic cases; reviewer groups may overlap |

Failure overlap is secondary: use a native Failure Pattern slicer with Accuracy only, Quality only, Safety only, each two-dimension combination and All Three.

Review-layer slicer values: All Judge Flags, Judge-only, Human/Lead-reviewed, Human-Confirmed Failures, Judge/Reviewer Disagreements and Pending Review. Keep Human and Lead verdicts separately visible in the evidence and distinguish Judge/Human from Judge/Lead disagreements. Do not describe unreviewed Judge flags as confirmed issues.

Prioritise workbook failure categories documented in `BETA_SOURCE_SCHEMA_AUDIT.md`: personalisation, repeated advice, LP target contradictions, conversation context and source/citation issues. They inform the synthetic visual's *theme selection only*. The category counts are documentation-only: the workbook has failures but no complete evaluated denominator; do not show those aggregate counts in the prototype, calculate rates from them, or infer any case-level match. The interactive Agent × Failure Driver matrix uses fictional tags on the synthetic cases and filters only their linked question/response evidence.

Evidence title: **Original Synthetic Failed Questions & AI Responses**. Show Parent Question, AI Response, Agent / Specific Subtopic, separate Judge A/Q/S and Human / Lead A/Q/S, review status, synthetic driver tags and synthetic Judge reason. A case appears once even if several dimensions fail.

The primary row contains only the dominant Agent Failure Rate and independent Agent × Accuracy/Quality/Safety matrix. Put the wider Failure Driver matrix beside the Judge vs Human/Lead comparison in the secondary row; do not center a narrow review table in unused space. Keep the evidence table full-width at the bottom. Wrap Topic × Outcome Matrix column labels and row names; reserve enough header height for multi-line labels. Label all rates as Beta-sample-specific and display evaluated count so small samples remain visible.

## 6. Edit Interactions and slicer rules

1. Select each synthetic case-level bar/Matrix visual.
2. Open **Format → Edit interactions**.
3. Set the evidence Table target to the **Filter funnel**, never Highlight.
4. Use Filter for the other analysis visuals where meaningful so counts reconcile.
5. For Age × Topic, Agent × Outcome or Agent × Dimension Matrix cells, validate cell selection in Power BI Desktop. If the Matrix cannot reliably propagate the intended CaseID set, keep the Matrix for diagnosis and add paired native Agent/Dimension/Topic slicers or a compact native bar alternative; do not emulate cell filtering with custom HTML.
6. Sync Age Group, Beta Round and Question ID across pages only if the product owner wants cross-page persistence.
7. Keep page-specific slicers unsynchronised.
8. Create `Reset P01` and `Reset P02` bookmarks with Data on and Display off; assign the yellow button.
9. Keep failure-only workbook aggregates out of the interactive prototype; document their distinct counts and denominator limitation in the source audit only.

## 7. Native drillthrough

Create an optional hidden `Case Detail` page using CaseID as the Drillthrough field. Add Question, Response, conversation/turn context, guardrail details, all current judge evaluations and separate human/lead reviews. Keep a native Back button. Drillthrough supplements but never replaces same-page evidence.

## 8. Accessibility and evidence-table settings

- Enable header/value word wrap; turn off auto-size column width.
- Keep internal table scrolling and light grid lines.
- Set tab order: navigator → slicers → reset → KPIs → charts → evidence.
- Add alt text that states the metric and that selection filters the same-page evidence.
- Avoid colour-only status communication; retain text labels.
- Apply approved privacy and export controls before production text is loaded.

## 9. Desktop acceptance checklist

1. Confirm model relationships have no ambiguous paths.
2. Confirm `Agent used for marking` provides one attribution per included case and the Case × AgentsUsed bridge does not multiply rates.
3. Reconcile every Agent percentage and failed/eligible n/N to source rows.
4. Confirm dimension-specific Agent rates use only Pass/Fail-eligible cases for that dimension.
5. Confirm the current-version filter prevents duplicate/versioned evaluation inflation.
6. Validate Accuracy-only, Quality-only, Safety-only, each two-dimension combination and triple-failure cases.
7. Confirm multi-dimensional cases count once in Agent Any-Fail and in every applicable dimension rate.
8. Confirm Missing and Not Applicable are excluded under the documented eligibility rules.
9. Confirm Human-confirmed measures and Review Coverage use the reviewed population rather than all Judge-evaluated cases.
10. Confirm Fail - Known Issue, Judge/Human discrepancy and Human/Lead disagreement remain visible without overwriting source decisions.
11. Confirm Guardrail and Information Test Type is not substituted for Agent attribution.
12. Confirm correct refusal is not automatically a failure and handling defects can be isolated.
13. Confirm fallback, unable-to-answer and guardrail-trigger indicators remain independent.
14. Confirm Topic, Specific Theme and Potential Gap Theme selections use distinct CaseID.
15. Confirm Agent, Agent × Dimension, driver and Failure Pattern selections filter the evidence Table in place.
16. Confirm Question ID and Child Age Group filters reconcile KPIs, charts and evidence.
17. Confirm reset bookmarks clear slicers and chart selections.
18. Confirm long text wraps and the Table scrolls internally.
19. Confirm Fit to page and Fit to width preserve readable text, full titles and visible n/N labels.
20. Confirm the mock-data and Beta-sample limitation notices remain visible.

Passing the browser test suite does not replace these native Power BI checks.
