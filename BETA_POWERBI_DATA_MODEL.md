# Beta Analytics Power BI Data Model

## Recommended star schema

| Table | Grain | Key fields | Purpose |
|---|---|---|---|
| `DimCase` | One row per parent question / conversation turn | CaseID, ConversationID, TurnNumber | Approved question/response text, Topic, Subtopic, TestType, AgentAttributionKey, age, round |
| `FactEvaluation` | CaseID × Dimension × AssessmentVersion | EvaluationID, CaseID, DimensionKey | Current judge result, scores and judge reason references |
| `FactHumanReview` | CaseID × Dimension × ReviewLayer × ReviewVersion | ReviewID, CaseID, DimensionKey | Human and lead verdicts, reviewer role, known-issue and discrepancy flags |
| `FactGuardrail` | One row per guardrail evaluation/event | GuardrailEventID, CaseID | Passed, behaviour, category and governed handling result |
| `FactFallbackSignal` | One row per verified fallback signal | FallbackSignalID, CaseID | Proposed until source/event taxonomy is approved |
| `BridgeCaseKeyword` | CaseID × Keyword | CaseID, KeywordKey | Multi-valued keyword filtering |
| `BridgeCaseFailureDriver` | Synthetic CaseID × FailureDriverKey | CaseID, FailureDriverKey | Fictional, overlapping driver tags used only by the synthetic prototype |
| `BridgeEvaluationReason` | EvaluationID × FailureReason | EvaluationID, FailureReasonKey | Multiple failure reasons without duplicating evaluation rows |
| `BridgeCaseAgentUsed` | CaseID × AgentKey | CaseID, AgentKey | Multi-agent execution chain from `AgentsUsed`; not used for the primary agent-rate denominator |
| `DimAgent` | One row per approved Agent label | AgentKey | Single attribution from `Agent used for marking`; provides Agent rate axis and slicer |
| `DimDimension` | Accuracy / Quality / Safety | DimensionKey | Stable sort and slicer |
| `DimTopic`, `DimSubtopic`, `DimKeyword`, `DimFailureReason` | One row per governed taxonomy member | Surrogate key | Shared labels and sort order |
| `DimAssessmentVersion` | One row per judge/review model or marking snapshot | AssessmentVersionKey | Current-vs-history control |
| `DimDate`, `DimAgeGroup`, `DimBetaRound`, `DimTestType` | Standard dimensions | Dimension keys | Shared slicers |

## Relationship rules

- Use single-direction 1:* relationships from dimensions to facts.
- `DimCase` filters facts by CaseID. Avoid global bidirectional relationships.
- `DimAgent` filters `DimCase` through the single `AgentAttributionKey` used for performance. The Case × AgentUsed bridge is a separate optional operational path and must not multiply the performance denominator.
- For Keyword or Failure Reason selection to filter the same-page evidence table, use a scoped bridge path. If Power BI reports ambiguity, use a disconnected slicer/axis and `TREATAS` rather than enabling Both throughout the model.
- The synthetic Agent × Failure Driver matrix uses `BridgeCaseFailureDriver` and a row-visibility measure to filter synthetic case evidence. Do not populate this bridge by matching workbook aggregate categories to source case IDs; the failure-only workbook has no verified case-level mapping and remains documentation-only.
- Use `IsCurrent = TRUE()` or a governed Current Version measure for default pages. Historical versions remain queryable on a hidden QA page, not mixed into current KPIs.
- Keep restricted text in `DimCase`; apply row-level access and export controls as required.

## Same-page evaluation selection → case evidence

A single-direction `DimCase` → `FactEvaluation` relationship does not automatically let a Dimension or Failure Reason selection filter fields displayed from `DimCase`. Do not assume Edit Interactions alone fixes that filter direction.

Preferred implementation: keep the star schema single-direction and add a row-visibility measure to the evidence Table. Apply it as a visual-level filter equal to 1. The selected Dimension, Judge status, Agent and reason context remains on `FactEvaluation`; `TREATAS` tests the current evidence CaseID against that context.

```DAX
Evidence Case Visible =
VAR MatchingEvaluationRows =
    CALCULATE(
        COUNTROWS(FactEvaluation),
        FactEvaluation[IsCurrent] = TRUE(),
        TREATAS(VALUES(DimCase[CaseID]), FactEvaluation[CaseID])
    )
RETURN IF(MatchingEvaluationRows > 0, 1, 0)
```

For a failure-only evidence table, include `FactEvaluation[JudgeVerdict] = "Fail"`. Failure Reason uses the same pattern through `BridgeEvaluationReason`. Agent chart selection already reaches `DimCase` through `AgentAttributionKey`; the measure still preserves combined Agent + Dimension filtering.

Alternative: create an isolated Case × Dimension selection bridge and use a single scoped bidirectional relationship between that bridge and `DimCase`. Validate Model view for ambiguity. Do not enable bidirectional filtering on every fact relationship.

## Synthetic driver selection → case evidence

The browser prototype's fictional driver tags map to synthetic QuestionIDs only. In a Power BI synthetic-design copy, keep `DimFailureDriver` disconnected or single-direction into the bridge, then apply a visual-level visibility measure to the evidence Table. Agent selection continues through `DimCase`; the measure checks both the selected driver case set and the current evidence row.

```DAX
Synthetic Driver Evidence Visible =
VAR CurrentCase = SELECTEDVALUE(DimCase[CaseID])
VAR DriverCases =
    CALCULATETABLE(
        VALUES(BridgeCaseFailureDriver[CaseID]),
        TREATAS(
            VALUES(DimFailureDriver[FailureDriverKey]),
            BridgeCaseFailureDriver[FailureDriverKey]
        )
    )
RETURN
    IF(
        NOT ISBLANK(CurrentCase)
            && CONTAINS(DriverCases, BridgeCaseFailureDriver[CaseID], CurrentCase),
        1,
        0
    )
```

Apply the measure as a visual-level filter equal to 1 for the evidence Table. Keep source workbook summary tables out of this filter path; aggregate category totals are not case-level driver records.

## Core DAX pattern

```DAX
Cases in View = DISTINCTCOUNT(DimCase[CaseID])

Evaluated Cases =
CALCULATE(
    DISTINCTCOUNT(FactEvaluation[CaseID]),
    FactEvaluation[IsCurrent] = TRUE(),
    FactEvaluation[JudgeVerdict] IN { "Pass", "Fail" }
)

Any Judge Failure =
CALCULATE(
    DISTINCTCOUNT(FactEvaluation[CaseID]),
    FactEvaluation[IsCurrent] = TRUE(),
    FactEvaluation[JudgeVerdict] = "Fail"
)

Human Confirmed Failures =
CALCULATE(
    DISTINCTCOUNT(FactHumanReview[CaseID]),
    FactHumanReview[IsCurrent] = TRUE(),
    FactHumanReview[ReviewLayer] = "Human",
    FactHumanReview[NormalizedVerdict] = "Fail"
)

Dimension Failure Rate = DIVIDE([Any Judge Failure], [Evaluated Cases])

Agent Eligible Cases =
CALCULATE(
    DISTINCTCOUNT(DimCase[CaseID]),
    FILTER(
        VALUES(DimCase[CaseID]),
        [Applicable Judge Results] > 0 && [Missing Judge Results] = 0
    )
)

Agent Any-Fail Cases =
CALCULATE(
    DISTINCTCOUNT(FactEvaluation[CaseID]),
    FactEvaluation[IsCurrent] = TRUE(),
    FactEvaluation[JudgeVerdict] = "Fail",
    KEEPFILTERS(
        FILTER(VALUES(DimCase[CaseID]), [Missing Judge Results] = 0)
    )
)

Agent Any-Fail Rate = DIVIDE([Agent Any-Fail Cases], [Agent Eligible Cases])

Agent Dimension Eligible =
CALCULATE(
    DISTINCTCOUNT(FactEvaluation[CaseID]),
    FactEvaluation[IsCurrent] = TRUE(),
    FactEvaluation[JudgeVerdict] IN { "Pass", "Fail" }
)

Agent Dimension Fail Cases =
CALCULATE(
    DISTINCTCOUNT(FactEvaluation[CaseID]),
    FactEvaluation[IsCurrent] = TRUE(),
    FactEvaluation[JudgeVerdict] = "Fail"
)

Agent Dimension Failure Rate = DIVIDE([Agent Dimension Fail Cases], [Agent Dimension Eligible])
```

`Any Judge Failure` evaluated on a Dimension axis is an independent per-dimension count. A separate calculated table or measure must generate the exclusive overlap pattern.

## Power Query outline

1. Select the authoritative workbook snapshot.
2. Promote the three header rows using an explicit field mapping rather than concatenating arbitrary merged cells.
3. Remove blank physical rows and validate source key completeness.
4. Create a stable de-identified CaseID from the governed source key.
5. Select overall Accuracy, Quality and Safety result columns and unpivot them to `EvaluationDimension` / `JudgeVerdictRaw`.
6. Normalize only explicit values: Pass, Fail, Fail - Known Issue, NA, blank. Retain raw values.
7. Unpivot human and lead A/Q/S fields into the review fact.
8. Add source workbook, assessment version, load time and IsCurrent.
9. Parse GuardrailsDetails JSON into separate passed, topics, message and behaviour fields.
10. Reject duplicate current keys and unexpected status values in refresh QA.

## Privacy and governance

Production case text is restricted. Use de-identified keys, approved paraphrases where necessary, least-privilege access, export restrictions, and minimum-cell suppression for small age/test-type groups. The browser prototype contains synthetic data only.
