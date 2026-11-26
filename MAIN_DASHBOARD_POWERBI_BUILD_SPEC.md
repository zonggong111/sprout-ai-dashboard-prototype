# Main Dashboard — Native Power BI Build Specification

Validation date: **24 November 2026**

This specification maps the existing Main Dashboard to native Power BI components. It is a presentation and interaction contract only: the Streamlit transformations, source fields, metric definitions, numerators, denominators, aggregation rules, date logic and analytical scope remain unchanged.

## 1. Page inventory

| Page | Existing analytical scope | Native Power BI implementation |
|---|---|---|
| Parent Portal Reach | Reach KPIs, usage trend, new/returning mix, weekday-hour activity, tracked actions and resource pillars | Cards, Line chart, 100% stacked bar or two-row Matrix with data bars, Matrix conditional formatting, ranked Bar charts |
| Sprout Usage | Input method, conversation intensity, language where available, response-quality and feedback signals | Cards, Bar charts, Line/Column charts, Matrix and validation Table |
| Entry & Journey | Portal-to-Sprout funnel, conversion/activity KPIs, conversation trend and entry-point performance | Funnel, Cards, Line chart, clustered Bar chart and summary Table |
| Topics & Trends | Ranked parent topics, selected-topic summaries and time-grain trend | Bar chart, Cards/Matrix, Line chart and slicers |
| Repeated Questions | Ranked repeated-question clusters and full example evidence | Bar chart, Matrix/Table with expandable hierarchy, native drillthrough by cluster ID |
| Feedback Overview | Feedback KPIs, positive/negative/general balance and negative-reason distribution | Cards, Donut or 100% stacked bar for mutually exclusive rating labels, ranked Bar chart and Table |
| Explore Feedback Cases | Reason/topic selection and complete question, response and feedback evidence | Slicers, Table/Matrix and native CaseID drillthrough; no modal or custom visual |
| Operations & AI Quality | Service reliability, latency, alerts, automated flags, human review, token use and illustrative cost | Cards, Line chart, ranked Bar chart, clustered Column charts, Matrix and assumptions Table |

All eight page names and navigation positions are retained.

## 2. Shared 16:9 design system

- Reference page: 1440 × 810 px, `#F5F7F9` canvas.
- Navigation/filter panel: 174–190 px, dark navy `#18364F`.
- Active navigation: `#31536D` fill with `#F2C94C` left rule.
- Visuals: white fill, 1 px `#D8E1E7` border, square corners, no shadow.
- Typography: Segoe UI; page title 26–28 px; visual title 14–16 px; table 11–13 px.
- Palette: navy `#24476A`, teal `#238F8A`, blue `#5F83A4`, violet `#7162A6`, warning `#D49A35`, critical `#984B4B`.
- KPI Cards use a 3 px teal top rule. Status-specific cards may use blue, amber or red only when the existing metric semantics justify it.
- Keep the synthetic/prototype notice visible. Use the yellow reset button with a page Bookmark in Power BI.

## 3. Shared fields, measures and filters

The existing global Period, Selected Dates, Time Granularity and Environment controls retain their current semantics. Implement them as native slicers. The date preset is a disconnected parameter or calculation group that resolves to the same date range as the Streamlit implementation. Day/Week/Month is a field parameter or calculation group and must not change the underlying measure definitions.

Metric ownership and current status are defined in `src/metric_traceability.py`. Preserve every listed metric ID and status. Do not substitute device category for access channel, infer scroll depth, reinterpret Judge flags as confirmed failures, or present illustrative operating cost as actual expenditure.

## 4. Page visual mapping and fields

### Parent Portal Reach

- Cards: Unique PP users, First-time users, Returning users, Page views, Average engagement per session.
- Line chart: Date grain on X; distinct users and page views as measures.
- Audience mix: first-login classification with distinct user count and share.
- Weekday × hour Matrix: weekday rows, SGT hour columns, page-view count and conditional background colour.
- Ranked Bar charts: explicit action-event count; resource-card clicks grouped by content pillar.

### Sprout Usage

- Cards retain the current distinct-user, message, conversation and intensity measures.
- Bar/Matrix views use the existing input-type, turn-depth, follow-up and language fields.
- Response-quality signals retain separate fallback, unsuccessful and guardrail flags.
- Submitted ratings remain separate from operational or evaluation outcomes.

### Entry & Journey

- Native Funnel: Parent Portal users → entered Sprout → sent a user message, using distinct users at every stage.
- Conversion Cards: Entered Sprout AI, Conversations Started and Conversion Rate.
- Activity Cards: Messages Sent and Messages per Conversation.
- Line chart: started conversations and user messages by selected time grain.
- Clustered Bar: entered sessions and started conversations by entry point; show activation rate in tooltip/table.

### Topics & Trends

- Ranked Bar: question count by existing topic/category.
- Supporting summaries retain the current selected-category logic.
- Line chart: question volume by selected time grain and existing category selection.
- Category and time-grain selections filter only analytically related topic visuals.

### Repeated Questions

- Ranked Bar: cluster size by representative repeated-question cluster.
- Matrix/Table: category, representative wording, count and example phrasings.
- Use a native cluster-ID drillthrough for complete evidence. The same-page ranked list remains visible.

### Feedback Overview

- Cards: current feedback totals and negative-share definitions.
- Donut/100% stacked bar: positive, negative and general labels only because these are mutually exclusive recorded rating types.
- Ranked Bar: negative feedback reason count. Reasons may overlap; do not use them as a donut distribution.
- Supporting Table preserves the existing reason denominator and separate conversation/backend population notice.

### Explore Feedback Cases

- Slicers: existing feedback reason, topic/category and written-feedback state.
- Table/Matrix: complete synthetic case evidence, including question, response, selected reasons and recorded feedback.
- Native CaseID drillthrough replaces web-only expansion in Power BI. Do not use a pop-up or third-party visual.

### Operations & AI Quality

- Cards: System Availability, API Error Rate and P95 Response Time.
- Line chart: P95, average and P50 technical response time by selected grain.
- Ranked Bar: Critical and Warning alert counts.
- Cards and clustered Column chart: LLM Judge flags and human-review activity remain distinct.
- Cards and clustered Column chart: input/output token usage and illustrative estimated cost.
- Assumptions/definitions remain a native Table or collapsible Power BI bookmark panel.

## 5. Interaction configuration

1. Global date, grain and environment slicers filter all eligible visuals using the existing semantics.
2. Ranked category charts filter only the related analysis and evidence Table; set **Edit interactions → Filter**, not Highlight, where exact case reconciliation is required.
3. Do not automatically cross-filter statistically unrelated operational, feedback and usage populations.
4. Reset is a native Button assigned to a page Bookmark with Data on and Display off.
5. Use synced slicers only for the shared Period, Date, Grain and Environment fields.
6. Use native Drillthrough for CaseID or cluster detail; same-page evidence remains visible where it exists in Streamlit.
7. Validate Matrix-cell filtering in Power BI Desktop. If it cannot reliably resolve the intended case population, use an adjacent native slicer or ranked Bar chart.
8. For Metric Traceability, cluster examples and other long details, use a native open/close Bookmark pair. Reserve a fixed detail slot in the upper part of the report canvas, above every trigger row; never append the table below the report. On the 1440 × 810 page, place the Table/Matrix at X=206, Y=110, W=1218, H=220. Keep each trigger in its existing row below the panel. Enable the native visual's internal vertical scrollbar and word wrap. The open bookmark shows the detail group and temporarily hides only the visual group underneath that fixed slot; the close bookmark restores those visuals. Original measures, columns, filters, and chart definitions remain in the model and closed state.

### Fixed detail bookmarks — exact implementation

For each page/detail type, create two display-only bookmarks and assign them to native buttons:

1. In **View → Selection**, group only the visuals occupying the fixed detail slot as `Detail slot visuals`, the detail Table/Matrix as `Detail panel`, and the close button as `Detail close`.
2. `Detail Closed`: show `Detail slot visuals`; hide `Detail panel` and `Detail close`.
3. `Detail Open`: hide only `Detail slot visuals`; show `Detail panel` and `Detail close`. Keep the regular report header, slicers, unrelated visuals and trigger visible.
4. For both bookmarks, turn **Data off**, keep **Display on**, and use **Selected visuals** after selecting the three groups. This preserves current filters and selections.
5. Place the detail Table/Matrix at **X=206, Y=110, W=1218, H=220**. Leave every existing trigger row below it. Use a fixed visual size; enable the visual's vertical scrollbar, wrap headers and values, and turn off automatic column-width sizing.
6. Assign each existing detail trigger to `Detail Open` and the close/back button to `Detail Closed`. Do not create a page-level scroll area, tooltip, expander, or a new page for these same-page details.

The open state may temporarily replace only the visuals underneath the fixed detail slot in the same canvas. It must not move the report page boundary or change slicer state. Closing the panel restores the exact original chart layout.

## 6. Geometry

Use a 174–190 px left panel. The remaining width is a 12-column grid with 10–16 px gutters. Title/status area is 60–70 px high; KPI rows are 58–100 px; primary visual areas are sized proportionally to the existing chart and label requirements. Every original visual on a Main Dashboard subpage remains on that same 1440 × 810 page and is visible in Power BI **Fit to page** mode. Do not use page navigation, bookmarks or hidden states to remove an original visual from the page merely to achieve fit.

Keep date-axis labels horizontal and readable at laptop fit sizes. Reduce the displayed tick-label frequency on long Entry & Journey and Operations & AI Quality axes (no more than four date labels at the tested range); for Topics & Trends, show alternate weekly labels when the selected range is dense and keep all data points in the series. Tick density is a presentation choice, not a filter or aggregation change.

The Streamlit reference uses page-specific grid placement only. At narrower browser sizes it returns to vertical flow for accessibility; this responsive fallback does not alter the fixed 16:9 Power BI page contract.

The Streamlit detail state uses a fixed overlay above its trigger inside the existing canvas. It does not append content or extend the page; the detail panel and its Table/Matrix retain their own fixed heights and internal scrollbars. Power BI parity is the exact Selection Pane and display-only Bookmark implementation above, using native Buttons and a native scrollable Table/Matrix.

## 7. Compatibility and validation status

Browser validation confirms the Streamlit implementation, navigation, filters and unchanged metric output. Power BI Desktop is not installed in this environment, so relationship ambiguity, Edit Interactions, bookmark state, drillthrough behaviour, keyboard order and Fit-to-page rendering still require Desktop acceptance testing.

No Plotly hover behaviour, Streamlit expander, HTML styling or browser state is a required report feature. Each has a native target above.
