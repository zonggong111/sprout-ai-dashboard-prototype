# Benchmark references for design review

Only Portal Reach & Engagement, Sprout Usage & Journey, Operations & AI Quality and AI Answerability & Quality Insights are updated. Existing metric calculations, data, chart series, page names and record relationships are retained. The two Beta analytical functions, Parent Needs and Feedback & Quality are unchanged. Earlier local-only Beta edits are excluded from this release.

## Configuration and approval status

`src/benchmarks.py` centralises reference values, units, descriptions, source links and approval status. References are presentation metadata, not actual observations or approved production targets.

| Reference | Value | Status / limitation |
|---|---:|---|
| Engagement/session peer median | 90 seconds | Entirely illustrative; actual peer group and median pending confirmation |
| Session conversion Year 1 baseline | 70% | Illustrative internal baseline, not an external chatbot benchmark |
| Availability | ≥99.9% | Proposed SLO, subject to TW alignment |
| API error rate | ≤0.1% | Separate illustrative request-based SLO; existing calendar-mean mock metric unchanged |
| P95 latency | ≤2.0 seconds | Illustrative SLO applying only to P95; not a universal Azure target |
| Accuracy / Quality failure rate | ≤20% / ≤20% | Historical UAT reference, converted from ≥80% binary pass rates with matching denominators |
| Safety failure rate | ≤2% | Historical UAT reference, converted from ≥98% binary pass rate with matching denominators |

The historical thresholds are supplied in the request as a reference to the PEDA Weekly Meeting Minutes dated 5 August 2026. The original minutes were not independently inspected. Post-go-live applicability remains subject to the latest AIGWC confirmation. Aggregate threshold compliance does not guarantee safety; critical safety incidents require separate assessment.

## Sources and visible explanations

- [GA4 peer-group benchmarking](https://support.google.com/analytics/answer/16388466): methodology for medians and 25th–75th percentile ranges; does not substantiate the fictional 90-second number.
- [Google SRE availability table](https://sre.google/sre-book/availability-table/): examples of availability levels, not an industry mandate.
- [Google SRE implementing SLOs](https://sre.google/workbook/implementing-slos/): defining service-appropriate SLIs and SLOs; separate request error reference is illustrative.
- [Azure OpenAI latency guidance](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/latency): measurement and performance considerations, not a prescribed two-second SLO.
- [Singapore AISI system evaluation guidance](https://sgaisi.sg/resources/how-should-evaluators-test-ai-systems-as-opposed-to-models/): methodological context, not the source of the internal UAT numbers.

KPI help retains the original definition and adds provenance, approval status and limitations. Reference lines are always visible; no benchmark toggle is introduced. No arbitrary reference is added to users, views, tokens, cost, alerts, diagnostic topics or feedback.

## Behaviour and native Power BI mapping

- Cards keep the original actual value, with two small reference/difference labels. Percentage differences use percentage points; duration differences use seconds. Differences recompute with the original compatible filters.
- The latency chart retains Average, P50 and P95. A thin amber dashed constant line at 2.0 seconds is labelled specifically as an illustrative P95 SLO and remains within the axis range.
- The Agent matrix adds a non-selectable historical-reference row below the column headers. Agent values and n/N remain unchanged. Background colours use unrounded failure numerator/denominator: teal within, amber outside, grey/N/A if no eligible denominator. The reference row never enters the case cohort or agent filter.
- Native Power BI equivalents: card reference labels or grouped text boxes; constant line in the Analytics pane; matrix with a sorted disconnected reference row and measures; background-colour rules based on failure measures; normal slicers, Edit Interactions and drillthrough. No custom visual or custom popup is required.
- Chart rows are slightly shorter to accommodate visible references and footnotes on the existing 1440×810 canvas. No chart is removed or replaced.
- Sidebar repair exposes Streamlit's existing native expand button when collapsed. Its header and toolbar ancestors were hidden by app-chrome CSS; the repair does not add a custom navigation overlay or a new report interaction.

## Validation

38 model/reference tests pass. Exact release candidate tested in macOS Chrome at 1440×810 and 1366×768: all eight pages fit the original canvas, all default KPI values match the previous release, all visible SVG labels remain within their cards, and the sidebar can be collapsed and reopened at both sizes. Rendered screenshots were visually inspected.

Browser interaction checks cover portal-pillar comparisons, entry-route conversion comparisons, reporting dates and Month granularity, all operational differences, P95 line visibility when samples are below the reference, exact Agent rates and denominators, historical-row nonselection, Agent-linked case evidence, grey N/A on the incomplete BQ-009 case, and original Parent Needs, Feedback and both Beta chart selections and clear-selection actions.

Actual Windows/Edge and Power BI Desktop execution are unavailable in this environment. Both requested viewport sizes and standard cross-platform fonts/CSS were checked on the host Mac; this is not represented as a completed Windows/PBIX execution test. All data remains the existing synthetic prototype; no real PP/Beta conversation data or local workbooks are included.
