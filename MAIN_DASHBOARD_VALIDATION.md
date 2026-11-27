# Main Dashboard local validation

Working URL: http://localhost:8503/?section=main

The running Streamlit process uses `sprout_ai_dashboard_deploy/dashboard.py` on port 8503. The five Main pages show their related analytical groups together. Usage/Journey, Topic/Recurring and Overview/Cases switching controls have been removed. Beta source files are unchanged by this refinement.

## Current screenshots

`outputs/integrated_review/{viewport}_{page}.png`, where viewport is `1440x810`, `1440x900`, `1366x768` or `1920x1080`, and page is:

1. Portal Reach & Engagement
2. Sprout Usage & Journey
3. Parent Needs
4. Feedback & Quality
5. Operations & AI Quality

Older screenshots in other output directories document earlier layouts and are not the current design.

## Checks

- `scripts/test_integrated_main.py`: all five pages at four viewports; expected simultaneously rendered chart counts 4, 5, 3, 2, 4; no Main page scrolling; no primary analytical bookmarks; actual chart elements stay within their cards; no Streamlit exceptions.
- `scripts/test_main_chart_interactions.py`: real mouse clicks on portal dates, topics, clusters, entry routes, feedback types and negative reasons; date/grain/reset controls; traceability, cluster details, full cases and matrix Back navigation.
- Topic selection Healthy Eating / Nutrition updates the topic trend and recurring population to 4 clusters and 18 variants. Cluster selection displays the actual exported example phrases in the evidence region.
- Entry selection changes connected conversion counts and reset restores them. The daily activity export lacks route keys, so its population stays independent.
- Negative-reason selection changes the same-page case selector and question/response evidence. GA rating totals retain their separate denominator.
- `scripts/test_streamlit_beta_integration.py`: both unchanged Beta pages, navigation and existing interactions pass.
- Repository calculation tests: 66 passed. Browser checks exercise the deployed-copy application directly.

Screenshots of selected states and detail views are in `outputs/main_interaction_review/`.

## Trade-offs and platform boundary

Long evidence and supporting summaries use internal scrolling; full case records and technical details also have a dedicated detail view with Back. These map to native Power BI Table/Matrix scrolling and drillthrough or supplementary bookmarks. Related analytical charts remain together on the default canvas.

The fixed logical report body is 1200 × 675 (16:9). It scales down to fit laptops and stops enlarging above the reference size, preserving label alignment. Larger viewports therefore have space outside the report. No report-boundary overflow clipping is used to conceal content.

Rendered screenshots were inspected in macOS Chrome. Windows Chrome/Edge and native Power BI Desktop remain unverified. These checks were completed locally before publication.

See `MAIN_DASHBOARD_ANALYTICAL_LAYOUT.md` for allocation/wireframes and `MAIN_DASHBOARD_POWERBI_BUILD_SPEC.md` for the full visual inventory, source relationships, Edit Interactions matrix and native implementation mapping.
