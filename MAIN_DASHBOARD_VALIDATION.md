# Main Dashboard 16:9 Layout Validation

Validation date: **26 November 2026**  
Working application: `http://localhost:8503/?section=main`

## Scope and result

The eight existing Main Dashboard pages retain their original names, navigation, source data, transformations, metrics, chart types, filters, interactions and analytical content. This pass is layout-only: existing visual containers were repositioned and resized on a 1440 × 810 reference canvas, with tighter spacing and Power BI-compatible text wrapping. No chart was replaced, combined, removed or added.

The before and after metric inventories are byte-for-byte identical:

- `outputs/main_dashboard_review/before/metric_inventory.json`
- `outputs/main_dashboard_review/after/metric_inventory.json`

An earlier full project test run passed **66 tests**. That is historical: `python -m pytest -q` currently discovers no tests in this checkout. The live browser audit opens every Main Dashboard page at exactly 1440 × 810 and records an 810 px main scroll height for every page, with zero detected text overflow and zero text elements outside the report canvas.

| Page | Before scroll height | Final scroll height |
|---|---:|---:|
| Parent Portal Reach | 1961 px | 810 px |
| Sprout Usage | 984 px | 810 px |
| Entry & Journey | 1976 px | 810 px |
| Topics & Trends | 1518 px | 810 px |
| Repeated Questions | 1070 px | 810 px |
| Feedback Overview | 1301 px | 810 px |
| Explore Feedback Cases | 939 px | 810 px |
| Operations & AI Quality | 2167 px | 810 px |

The compact fixed canvas is used at desktop reference sizes. Below 1100 px width or 760 px height, the application returns to the existing vertical responsive flow so content remains accessible rather than clipped.

The 1440 × 810 reference-size audit above is retained. The final laptop-size browser acceptance was run at 1366 × 768 after the proportional-fit correction. At that viewport the canvas rendered at **1131.6 × 636.5 px (16:9)** and used **99.8%** of the available main-region width. All eight pages kept the main region and document at 768 px high; no text overflow or content outside the canvas was detected. Full-page screenshots are in `outputs/main_dashboard_final_review/`.

The longer date axes stay horizontal: Entry & Journey and Operations & AI Quality show at most four date ticks, while the Topics & Trends weekly axis shows alternate labels when needed and retains the complete plotted series. This changes tick density only, not the underlying chart data.

## Fixed-height detail panels

Every detail trigger across the eight pages now opens and closes a fixed-height overlay in the existing report canvas. The panel occupies a reserved area at the top of the canvas, above the trigger row; detail content is clipped to the panel and scrolls internally. The page and 16:9 canvas do not grow. This top placement also keeps nested “View full case” buttons on Explore Feedback Cases above their detail panel. Closing a panel restores the same visible chart inventory and geometry.

| State | Screenshot |
|---|---|
| Parent Portal source-validation details open | `outputs/main_dashboard_final_review/parent_portal_source_validation_open_laptop.png` |
| Metric Traceability open | `outputs/main_dashboard_final_review/parent_portal_metric_traceability_open_laptop.png` |
| Metric Traceability table scrolled internally | `outputs/main_dashboard_final_review/parent_portal_metric_traceability_scrolled_laptop.png` |

The live browser acceptance test in `scripts/test_main_dashboard_detail_panels.py` passes at 1366 × 768 and opens/closes all 16 unique detail actions across the eight pages, including a representative nested “View full case.” It verifies both Parent Portal buttons, Sprout Usage source-validation, Entry & Journey Metric Traceability, panel-above-trigger placement, unchanged canvas geometry, unchanged chart inventory outside the overlay, and the absence of page-height or scroll-position changes. Metric Traceability's table scroller measured 188 px high with 385 px of content and successfully scrolled internally. The canvas keeps a 1200 × 675 logical size and scales to 1131.6 × 636.5 px at this viewport; the Streamlit main region remains exactly 768 px before and after each interaction.

The Power BI guide maps the same interaction to native Buttons, display-only Bookmarks, the Selection Pane, and a fixed-height native Table/Matrix with its own scrollbar. Power BI Desktop bookmark rendering remains unverified.

## Screenshot inventory

The exact 1440 × 810 before/final folders contain all eight pages with matching filenames. Those captures document the earlier reference-size audit; the current laptop captures below are the final visual review after the Fit-to-Page correction and date-label adjustment.

- Before: `outputs/main_dashboard_fit_audit/before/`
- Final: `outputs/main_dashboard_fit_audit/final/`

The final audit geometry and overflow results are in `outputs/main_dashboard_fit_audit/final/audit.json`. A second capture at 1440 × 900 and its unchanged KPI inventory are retained under `outputs/main_dashboard_review/after/`.

| File | Page |
|---|---|
| `01_parent_portal_reach.png` | Parent Portal Reach |
| `02_sprout_usage.png` | Sprout Usage |
| `03_entry_journey.png` | Entry & Journey |
| `04_topics_trends.png` | Topics & Trends |
| `05_repeated_questions.png` | Repeated Questions |
| `06_feedback_overview.png` | Feedback Overview |
| `07_explore_feedback_cases.png` | Explore Feedback Cases |
| `08_operations_ai_quality.png` | Operations & AI Quality |

Current full-page laptop screenshots, captured at 1366 × 768:

- `outputs/main_dashboard_final_review/canvas_01_parent_portal_reach_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_02_sprout_usage_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_03_entry_journey_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_04_topics_trends_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_05_repeated_questions_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_06_feedback_overview_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_07_explore_feedback_cases_1366x768.png`
- `outputs/main_dashboard_final_review/canvas_08_operations_ai_quality_1366x768.png`

## Native Power BI parity

`MAIN_DASHBOARD_POWERBI_BUILD_SPEC.md` maps every page to native Cards, Bar/Column/Line charts, Matrix/Table visuals, slicers, Buttons, Bookmarks and Drillthrough. Browser-only expansion is not a required report interaction. Power BI Desktop is unavailable in this environment, so Desktop validation of relationships, Edit Interactions, bookmarks and drillthrough remains outstanding.

No GitHub push or public deployment was performed.
