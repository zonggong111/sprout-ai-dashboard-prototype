# Main Dashboard Power BI build guide

The current report has six Page Navigator destinations. Related chart groups are visible within each page. MAIN_DASHBOARD_ANALYTICAL_LAYOUT.md describes the integrated layout. The older inventory below traces original visual definitions; the current six-page mapping appears at the end of this guide.

## Visual inventory

| Original page | Original visuals and metrics | New destination and position | Source | Native Power BI visual |
|---|---|---|---|---|
| Parent Portal Reach | Unique portal users, first-time users, returning users, page views, average engagement per session | Portal Reach & Engagement, top cards | Cleaned GA events | Card |
| Parent Portal Reach | Usage trend, new versus returning | Portal Reach & Engagement, primary left | Cleaned GA events | Line chart, two-row Matrix with data bars |
| Parent Portal Reach | Weekday/hour heatmap and hourly trend | Portal Reach & Engagement, primary right | SGT hour and weekday derived from GA page views | Matrix with background formatting, Column chart in alternate bookmark |
| Parent Portal Reach | CTA and journey actions, resource-card clicks by pillar | Portal Reach & Engagement, lower row | Explicit GA action events and content pillar | Bar charts |
| Sprout Usage | Unique users, conversations, messages, messages per user and session | Sprout Usage & Journey, upper KPI strip | Cleaned conversations and GA event context as defined by the existing measures | Cards |
| Sprout Usage | Input type and conversation intensity | Sprout Usage & Journey, upper supporting band | GA message events and cleaned conversations respectively | Column charts |
| Sprout Usage | Conditional language and response-quality/feedback signal visuals and proposed-metric definitions | Sprout Usage & Journey, supporting detail, when source fields are available | Cleaned conversations and existing synthetic signal exports | Bar/Line/Column charts and Table |
| Entry & Journey | Parent Portal to Sprout funnel, conversion cards and activity cards | Sprout Usage & Journey, lower left and conversion strip | GA distinct users for funnel. Daily engagement export for overall cards. Route-bearing GA sessions for route-filtered conversion. | Funnel and Cards |
| Entry & Journey | Conversation activity and summary, entry-point performance and summary | Sprout Usage & Journey, lower centre and right | Daily engagement, route-bearing GA events and entry effectiveness export | Line chart, clustered Bar chart, Tables |
| Topics & Trends | Topic distribution, question volume trend and trend summary | Parent Needs, left analysis column | Cleaned conversations and topic export | Bar chart, Line chart and Table |
| Topics & Trends | Illustrative reviewed issues, feature interest and question evidence | Parent Needs, supporting detail | Feedback reason matrix, feature interest export, cleaned conversations | Matrix and Tables |
| Repeated Questions | Cluster count, similar variants, largest cluster, frequency chart, review, representative question and example phrasings | Parent Needs, right chart and evidence column | Repeated-question cluster export | Cards, ranked Bar chart and Tables |
| Feedback Overview | Total, positive, negative, general and negative share, submitted feedback mix | Feedback & Quality, left analysis column | GA submission types and existing feedback overview export | Cards, Column chart |
| Feedback Overview | Negative reasons and counts | Feedback & Quality, left lower chart | Separate conversation feedback export | Ranked Bar chart |
| Explore Feedback Cases | Reason, question category, matching cases, full question, response, comment and identifiers | Feedback & Quality, right evidence column and case drillthrough | Feedback submissions and reason/category export | Slicers, Table, native Drillthrough and Back button |
| Explore Feedback Cases | Advanced reason/category matrix | Feedback & Quality, supporting detail | Feedback reason matrix export | Matrix with background formatting |
| Operations & AI Quality | Availability, API errors, P95, technical response time, alert counts, supporting Average and P50 | Operations & AI Quality, left column and supporting detail | Existing provisional operational and latency measures over synthetic conversations | Cards, Line chart, Bar chart |
| Operations & AI Quality | Judge flags, review coverage, human-reviewed conversations, evaluation and review activity | Operations & AI Quality, right upper | Existing synthetic review measures | Cards, clustered Column chart |
| Operations & AI Quality | Total tokens, estimated cost, input/output token breakdown and processing assumptions | Operations & AI Quality, right lower | Existing synthetic token and cost measures | Cards, clustered Column chart and Table |
| All applicable original views | Metric Traceability and source validation notes | Lower fixed Traceability region or supporting detail view | Existing metric traceability mapping and definitions | Table or Matrix with internal scrolling |

## Edit Interactions matrix

Filter means recompute in the new context. All unlisted visual-to-visual pairs use **None**. The prototype does not require cross-highlighting.

| Page | Selection | Filter or navigation target | Independent visuals |
|---|---|---|---|
| Portal Reach & Engagement | Period slicer or usage trend date point | Date-scoped reach, audience, heatmap and action measures | Heatmap cells and action categories do not filter unrelated event classes. Keep distinct counts in their original grain. |
| Sprout Usage & Journey | Period and grain | Compatible Usage and Journey visuals | Usage inputs are GA messages. Conversation intensity is at conversation grain. |
| Sprout Usage & Journey | Entry route | Route-bearing conversion counts and entry-point summary | Portal funnel, daily activity trend and activity cards retain their original populations. |
| Parent Needs | Topic | Question trend, topic evidence and recurring clusters where the exact topic key matches | Feature interest and other summaries retain their own grain. No claim of confirmed knowledge gaps. |
| Parent Needs | Cluster | Cluster review and exact example phrases | Topic totals and question trends remain at question grain. |
| Feedback & Quality | Feedback type | Rating context and negative reason section visibility | GA feedback submission counts and the separate negative-reason denominator remain independent. |
| Feedback & Quality | Negative reason and topic | Cases at feedback-submission grain. Use a reason-to-case bridge with distinct case counts. | Positive/general ratings have no case evidence in the negative-only export. |
| Feedback & Quality | Case | Drillthrough using Feedback ID or validated unique CaseID, with Keep all filters enabled | Rating and reason totals retain their own report context. |
| Operations & AI Quality | Period and grain | Compatible operational trends and cards | Keep alerts, latency, review and token populations separate. |

The reason bar and case Table are visible together. In Power BI use a linked Reason slicer and case Table in the right evidence region. Use a native Drillthrough action from a reason or a case visual when navigating to a different report page.

## Benchmark and alignment refinement

The current benchmark definitions and source links are maintained centrally in `src/benchmarks.py`; affected metric definitions are in `src/master_catalog.py`. The 51% GA4 Engagement Rate reference is not applied to engagement seconds/session. It remains contextual until engaged-session and total-session fields are validated. UPAL's 44% monthly repeat-user result and the Parkinson's chatbot conversation-depth results are context only because their periods/definitions are not established as comparable. Parent Feedback now includes Positive Rating Rate = positive / (positive + negative), excluding general feedback, with a proposed 90% internal target pending confirmation. The PICU study's 44/46 result is contextual evidence, not an industry standard.

Keep the existing Negative Submission Share definition and all original rates. The historical Beta references remain Information and Recommendation Accuracy/Quality at 80% and Guardrail Safety at 100%; these are not approved production targets. Google Core Web Vitals LCP/INP are future Metric Dictionary requirements only until the corresponding real-user telemetry exists.

For layout parity, retain the native 1440 × 810 grid and align visual boundaries within each row. Group a local measure selector with its chart; set neighboring charts to the same row height. The Portal Reach trend/heatmap row and feature-usage row, the Usage & Journey selector/chart row, and the Feedback mix/reason/Matrix row use these shared boundaries. Exact target statuses, native visual mappings and selector/filter handling are documented in `04_POWERBI_IMPLEMENTATION_GUIDE.md` and `05_INTERACTION_MATRIX.md`.

## Selection Pane, bookmarks and reset

1. Create six custom 1440 × 810 pages, one per destination. Keep page navigation outside the content grid in the Streamlit preview. Use Power BI Fit to page.
2. On each merged page group the main visual sets in the Selection Pane. Name them Usage and Journey, Topic Trends and Recurring Questions, or Overview and Cases. Allocate separate non-overlapping regions beneath the shared report header and slicers; keep both sets visible.
3. Keep Usage and Journey, Topic and Recurring Questions, and Feedback analysis and Cases visible simultaneously. Use Display-only bookmarks solely for supplementary technical details. Keep Data off for display-only bookmarks.
4. In the traceability state, reserve the lower 320 logical pixels of the detail body for a Table visual. Keep its location constant. Use a dedicated Traceability visibility group with the back action and let the Table scroll internally. The overview and traceability groups use separate display states, so chart geometry stays intact and no detail overlays a chart.
5. For extensive cases and supporting detail, use hidden native drillthrough pages with Back navigation. Preserve existing fields, word-wrap long question and response fields, and leave Table or Matrix scrolling internal.
6. Implement Clear All Filters with a separate reset bookmark using Data on and Display off. Configure saved defaults for date, grain and page-specific slicers. The layout bookmarks retain Data off.

## Validation boundary

The Streamlit prototype implements these view states locally using standard report buttons, filters and fixed content areas. Preview testing in Chrome on macOS cannot establish native Power BI Desktop or Windows Chrome/Edge behavior. Validate those separately before deployment.

## Current six-page visual-by-visual native mapping

The current report has six Main destinations: Portal Reach & Engagement, iSprout AI Usage & Journey, Parent Needs, Parent Feedback, Can iSprout AI Answer Parents' Questions?, and Operations & AI Quality. The older five-page inventory above is historical traceability; the mapping below governs the current prototype. The exact field, counting rule, population and limitation for each ID are in the in-app Metric Dictionary (`src/master_catalog.py`).

| Current visual IDs | Native Power BI equivalent and interaction |
|---|---|
| PR-K01–PR-K06 | Six Cards. PR-K06 shows N/A until GA4 engaged and total sessions exist. The 51% published median is context only. |
| PR-V01 | Line chart with one Field Parameter measure, Date Table and Day/Week/Month grain parameter. |
| PR-F01–PR-F04 | One ranked bar chart switched by Field Parameter or disconnected measure selector; selection filters only source-compatible portal records. |
| PR-V03 | Matrix with weekday rows, Singapore-hour columns and conditional background formatting; select a cell to filter compatible events. |
| PR-V04 | Clustered horizontal bar chart of independent first-login and returning sets; N/A remains blank, never zero. |
| PR-V05–PR-V06 | Native horizontal bar charts; PR-V06 and PR-D01 use a dedicated page or drillthrough to source rows. |
| UJ-K01–UJ-K05 | Five Cards; the UJ-K05 research values are context text, not target comparisons. |
| UJ-V01 | Funnel visual with ordered, linked user/session stages. |
| UJ-V02 | Clustered horizontal bar chart with native Edit Interactions filtering linked entry sessions. |
| UJ-V03 | Line chart with a measure selector and Day/Week/Month Date Table grain. The selector and plot form one visual group. |
| UJ-V04–UJ-V05 | Native column charts, preserving separate GA event and backend conversation populations. |
| PN-K01–PN-K03 | Three Cards; undated historical group counts stay independent of selected reporting dates. |
| PN-V01–PN-V02 | Ranked horizontal bar charts; selection filters case IDs where an explicit relationship exists. |
| PN-V03 | Native line chart by Date Table period and topic. |
| PF-K01–PF-K06 | Six Cards. PF-K06 uses positive/(positive+negative); general feedback is excluded. A 90% proposed target may be shown with text and an orange reference, never as an approved standard. |
| PF-V01 | Native column chart of submission categories. |
| PF-V02 | Ranked horizontal bar chart of distinct linked negative cases; reason tags may overlap. |
| PF-V03 | Matrix with conditional background formatting and native topic/case filtering. |
| AA-K01–AA-K04 | Four Cards; fallback signals are separate from exclusive primary outcomes. |
| AA-V01 | Native 100% stacked bar for one exclusive primary outcome per pair. |
| AA-V02–AA-V04 | Native matrices with conditional formatting and source-compatible Edit Interactions; use pair ID drillthrough for full evidence. |
| AA-D01 | Native bar chart and case drillthrough for separate backend logs; do not join unrelated Beta/GA aggregates. |
| EP-K01–EP-K06 | Six Cards; distinguish any assessment from all required checks complete. |
| EP-V01 | Native line chart of weighted pass rates with orange dashed historical Beta reference series at A/Q 80% and Safety 100%; eligible checks drive numerators/denominators. |
| EP-V02–EP-V03 | Native Matrix with conditional formatting, numerator/denominator, applicability blanks and red adverse text against historical Beta references. |
| EP-D01 | Separate native compare page with Date Table periods, DAX weighted pass measures and bookmarks/drillthrough. |
| FI-K01–FI-K03 | Three Cards filtered within one selected evaluation-source layer. |
| FI-V01–FI-V03 | Ranked bar charts and Edit Interactions over the explicit case/reason bridge. |
| FI-V04 | Native Matrix of failed/eligible evaluated checks by measure. |
| SO-K01–SO-K05 | Five Cards with explicitly proposed or illustrative service references; API/AI latency is never labelled LCP or INP. |
| SO-V01–SO-V02 | Native line charts with Date Table and service-specific measures; use a dashed DAX reference series only for a comparable metric. |
| SO-V03 | Native bar chart of illustrative service alerts. |
| PN-E01, PF-E01, AA-E01, FI-E01 | Native Tables with wrapped question/response text, deliberate column widths, case ID drillthrough and Back button. |
| OPS-VITAL-LCP, OPS-VITAL-INP | Future Metric Dictionary requirements, not current visuals. Add native Card/line only after real-user p75 telemetry exists. |

Shared controls use native between-date slicers, Date Table/Field Parameters for grain, Field Parameters or disconnected selector measures for metric switching, Page Navigator or Bookmark Navigator for report views, Clear All Slicers/bookmark reset, and native information buttons plus Selection Pane/bookmarks for the persistent explanations. The Streamlit click-to-open detail screen maps to a native Drillthrough page; no custom visual or JavaScript is required. If a browser interaction's mechanics differ, preserve its selected context and business result through these native controls.
