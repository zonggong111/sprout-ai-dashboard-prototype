# Main Dashboard Power BI build guide

The report has five Page Navigator destinations. Related chart groups are now simultaneously visible within each page. MAIN_DASHBOARD_ANALYTICAL_LAYOUT.md specifies the integrated layout and supersedes the former primary bookmark-view arrangement. The inventory below retains original group names solely to trace the original visual definitions.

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

## Selection Pane, bookmarks and reset

1. Create five custom 1440 × 810 pages, one per destination. Keep page navigation outside the content grid in the Streamlit preview. Use Power BI Fit to page.
2. On each merged page group the main visual sets in the Selection Pane. Name them Usage and Journey, Topic Trends and Recurring Questions, or Overview and Cases. Allocate separate non-overlapping regions beneath the shared report header and slicers; keep both sets visible.
3. Keep Usage and Journey, Topic and Recurring Questions, and Feedback analysis and Cases visible simultaneously. Use Display-only bookmarks solely for supplementary technical details. Keep Data off for display-only bookmarks.
4. In the traceability state, reserve the lower 320 logical pixels of the detail body for a Table visual. Keep its location constant. Use a dedicated Traceability visibility group with the back action and let the Table scroll internally. The overview and traceability groups use separate display states, so chart geometry stays intact and no detail overlays a chart.
5. For extensive cases and supporting detail, use hidden native drillthrough pages with Back navigation. Preserve existing fields, word-wrap long question and response fields, and leave Table or Matrix scrolling internal.
6. Implement Clear All Filters with a separate reset bookmark using Data on and Display off. Configure saved defaults for date, grain and page-specific slicers. The layout bookmarks retain Data off.

## Validation boundary

The Streamlit prototype implements these view states locally using standard report buttons, filters and fixed content areas. Preview testing in Chrome on macOS cannot establish native Power BI Desktop or Windows Chrome/Edge behavior. Validate those separately before deployment.
