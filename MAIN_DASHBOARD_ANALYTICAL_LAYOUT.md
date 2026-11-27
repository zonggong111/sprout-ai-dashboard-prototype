# Main report visual allocation

All original visuals are inventoried in MAIN_DASHBOARD_POWERBI_BUILD_SPEC.md. This allocation supersedes the primary bookmark-view arrangement.

| Page | Upper region | Main analysis | Evidence and supporting region |
|---|---|---|---|
| Portal Reach & Engagement | Five existing reach cards | Usage and audience at left, wide weekday/hour matrix at right | Actions and resource pillars, source and traceability detail |
| Sprout Usage & Journey | Five usage cards and two supporting column charts | Funnel, activity line and entry route bars across the canvas, conversion and activity cards above | Activity and entry summaries within their respective visual groups |
| Parent Needs | Topic and trend at left, recurring cluster KPIs at right | Topic distribution, topic trend and recurring frequency chart simultaneously | Selected cluster review and actual exported example phrases on the right |
| Feedback & Quality | Feedback KPI strip | Rating distribution and negative reasons on the left | Reason/category selectors and matching question/response cases on the right |
| Operations & AI Quality | Reliability and review cards | Latency and alerts on the left, review activity on the right | Tokens, processing assumptions and supporting definitions |

## Wireframes

Portal uses a KPI strip followed by two visual rows.

Usage uses a 232-pixel supporting band over a 398-pixel Journey region. The funnel spans the journey region; conversion cards sit above the activity and entry charts. Activity and route summaries scroll internally as native Table equivalents.

Parent Needs uses two equally sized analysis columns. Each column has a chart region and an evidence or trend region. All chart groups stay mounted.

Feedback uses a 55/45 split between analysis and cases. Cases scroll inside their region.

Operations retains the reliability/review two-column grouping.

The report body uses a fixed 1200 × 675 logical canvas. Fit-to-page scales down on laptops and stops at the reference size on larger screens to avoid browser chart autosizing distortions. No chart is cropped to enforce the report boundary. Long case records, cluster variants and supporting summaries scroll internally, as native Power BI Tables can. Technical supporting content uses Back navigation rather than covering analytical charts.

## Relationships and Power BI interactions

Topic selections filter cleaned-conversation trends and the exact topic column in the cluster export. Cluster selections use representative-question keys to show exported examples. Frequency retains its original cluster counts.

Entry route selections filter conversion counts in route-bearing GA events. The daily engagement export lacks route keys and retains its own population.

Feedback reasons filter negative-feedback cases using the existing reason/category mapping. GA rating totals retain their independent denominator. Positive and General have no matching records in the negative-only case export.

Period filters apply only to sources with the corresponding date field. Distinct users and sessions are recalculated inside the selected date context.

Implement analytical visuals with native Cards, Bar/Column/Line charts, Funnel, Matrix and Table. Set related visual pairs to Filter in Edit Interactions and unrelated pairs to None. Use slicers for date, grain, route, topic and feedback selectors. Reserve Bookmarks for technical supporting details. Full case records use a hidden native drillthrough page with Keep all filters and Back.
