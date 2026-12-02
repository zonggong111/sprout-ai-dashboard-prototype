# AI Answerability & Quality Insights

New Main Dashboard page at `?section=main&page=7`. Existing five Main and two published Beta analytical functions remain unchanged. Existing Beta page indices 5 and 6 remain stable.

Exactly seven visuals use the existing fictional Beta QuestionID model. No real-workbook aggregates are joined to these records. Native Power BI equivalents: 100% stacked bar, conditional-format matrices, bar chart, slicers, Edit Interactions and dedicated case drillthrough.

## Definitions and limitations

- Baseline: 40 questions; 39 eligible evaluated cases; 14 eligible Judge flags; 7 proposed Fallback/Unable outcomes; 4/14 completed Human **or Lead** reviews of all failed dimensions.
- Accuracy, Quality and Safety percentages independently use current applicable Pass/Fail verdicts; Missing and N/A are excluded from each dimension denominator. These denominators need not equal the case-level eligible denominator.
- Fallback-trigger reasons and documented handling defects are separate, potentially overlapping signals, not an exclusive failure classification. Valid safe refusals are not labelled failures.
- Root-cause matrix uses only the existing `syntheticFailureDrivers` source tags on 15 Judge/Human/Lead flagged cases, including a human-only finding. Untagged cases remain Unclassified. Multiple tags can overlap. These are illustrative documented tags, not independently confirmed causal findings.
- Review groups overlap. Human/Lead confirmed counts are independent of Judge agreement. No final adjudication field exists; evidence explicitly states this rather than manufacturing a final review outcome.
- Topic, outcome and agent selections use actual synthetic QuestionID relationships. Handling-reason and cause selections restrict linked evidence and cause analysis without changing evaluated KPI denominators to a failure-only population.
- View Cases opens a separate evidence page, then full-text case detail; no overlay. Long theme matrices and evidence tables retain native internal scrolling.

## Validation

29 model/definition tests passed. Exact staged application tested in Chrome at 1440×810 and 1366×768: all eight pages rendered without outer vertical scrolling, clipping of KPI values or overlapping visual cards; new page has exactly seven visuals. Screenshots inspected. Seven browser interaction scenarios checked exact case IDs and full original parent question/AI response through drillthrough: unfiltered, topic/outcome cell, outcome bar, agent, handling reason, source cause × agent, pending review.

Browser tests were run on macOS Chrome at both requested viewport sizes. Actual Windows/Edge and Power BI Desktop execution are not available in this environment; no claim of an executed Windows/PBIX test is made. The report uses Arial/Helvetica, native visual patterns and a fixed 1440×810 fit-to-page canvas, without OS-specific functionality.
