# Beta Analytics Power BI Component Parity Audit

The browser prototype is a design demonstrator. Every visible report interaction maps to standard Power BI functionality; no browser-only behaviour is part of the target design.

| Prototype element | Native Power BI implementation | Required interaction | Status / caveat |
|---|---|---|---|
| Two page tabs | Page Navigator | Navigate only | Native |
| Age, round, Test Type, answerability outcome, human validation, failure pattern, Question ID | Dropdown Slicer | Filter all applicable visuals | Native; sync only shared slicers |
| Clear All Filters | Button + page reset Bookmark | Restore slicers and chart selections | Native; separate bookmark per page |
| KPI tiles | Card visual | Receive slicer and visual filters | Native |
| Ranked Topic and Agent-rate bars | Clustered bar chart | Edit Interactions → Filter | Native; Page 1 outcome/theme selections filter Topic counts, while Agent label shows percentage and n/N |
| Proposed Response Outcomes | Native 100% stacked bar | Segment filters evidence | Native; deliberately not a donut until a governed complete mutually exclusive source taxonomy exists |
| Specific Theme / Potential Gap | Matrix + conditional data bars | Row selection filters evidence | Native |
| Topic × Outcome and Age Group × Topic | Matrix + conditional background colour | Cell selection filters evidence where Desktop behaviour is reliable | Native; use the adjacent native slicers if Matrix cell selection cannot provide the required case filter |
| Agent × Evaluation Dimension | Matrix + conditional background colour | Agent/dimension cell filters evidence | Native; tooltip or secondary measure supplies failed/eligible n/N |
| Documented Failure Reasons | Matrix or Table | Row filters evidence | Native; reasons can overlap and are not an outcome taxonomy |
| Failure overlap pattern | Dropdown Slicer | Exclusive pattern filters evidence | Native; pattern supplied by model/DAX |
| Failed Subtopic rates and Review Status | Matrix | Row selection filters evidence | Native; show failure count, eligible count and rate as separate measures in Power BI |
| Evidence grid | Table visual | Always visible; receives Filter | Native; enable word wrap and internal scroll |
| Detailed inspection | Drillthrough page keyed by CaseID | Optional explicit drillthrough | Native; does not replace same-page evidence |

## Explicit exclusions

- No custom visual, HTML visual, word cloud, JavaScript chart, modal, pop-up, hover-only evidence, clickable chip control or automatic page navigation.
- No assumption that browser CSS data bars or heat cells are a Power BI custom visual. The target uses Matrix conditional formatting.
- No donut is shown while the final response-outcome taxonomy is ungoverned. The proposed stacked bar avoids implying an established production distribution.
- No result depends on DOM state. The semantic model and DAX define every count.

## Acceptance gate

Browser regression tests verify the design logic and same-page selection concept. Release still requires Power BI Desktop validation of relationship ambiguity, Edit Interactions, bookmarks, drillthrough, keyboard order, text wrapping, export controls and Fit to page / Fit to width layouts.
