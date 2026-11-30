# Changelog

This file records named releases of the Parent Portal & Sprout AI synthetic prototype. Dates use `YYYY-MM-DD`.

No semantic-version tags or GitHub Releases currently exist. The commits below are verified repository history, not retrospectively invented releases.

## 2026-11-30 — Seven-page native analytics update

- Activated the five-page Main Dashboard and two-page Beta Analytics renderer.
- Enlarged Main Parent Needs and Feedback evidence, restored source-linked content checks, and clarified user/session/source denominators.
- Preserved six primary modules on each Beta page, independent Judge/Human/Lead review logic, mock-data notices and full-text case details.
- Fixed current-context Portal event evidence and selection-bound case navigation.
- Preserved the Streamlit Cloud mount path when embedding the report, including hosts that suppress document referrers.
- Validated 23 model tests, 35 local layout states and 49 browser interaction/control checks. Windows and a built PBIX remain unverified.
- Retained original Main helpers, synthetic CSVs and legacy HTML/Streamlit UI for recovery.

## Historical unreleased notes

Contributor: Qiwen / Guozhen  
Verification status: Verified locally; not released

### Added

- Added the self-contained, synthetic two-page Beta Analytics proposal and Streamlit navigation.
- Added native Power BI model, measure, visual, interaction and acceptance specifications for Beta Analytics and all eight Main Dashboard pages.

### Changed

- Refined the Main Dashboard to a fixed 16:9 report layout while preserving its existing pages, metrics and interactions.
- Added same-page Beta evidence filtering, review-aware Agent failure insights and responsive-width canvas scaling.
- Classified synthetic outcomes into direct, conditional, safe refusal, fallback and unable-to-answer; kept handling defects separate and made Page 1 Direct Answer Rate 18/40 (45%).
- Added a case-linked synthetic Agent × Failure Driver matrix and separate Judge, Human and Lead review distinctions. Failure-only workbook aggregates remain documentation-only.
- Added fixed-height, internally scrollable Main Dashboard detail panels without increasing the report canvas.

### Fixed

- Packaged the Beta assets locally in the Streamlit component so they do not depend on localhost or external services; removed stale asset caching so reruns load edited files.

### Verification

- Beta Analytics browser acceptance: 21 passed.
- Live Streamlit Beta navigation/integration: passed.
- Main Dashboard Metric Traceability and repeated-question detail-panel scroll checks: passed at 1440 × 810.
- Eight Main Dashboard pages audited at 1440 × 810; detail-open states verified without page expansion or hidden/overlapping charts.
- Earlier project suite: 66 passed; current `pytest` invocation discovers no tests in this checkout.
- Power BI Desktop acceptance and deployment: not performed.

## Release entry template

Copy this block when a release is approved:

```markdown
## [v0.4.0] - YYYY-MM-DD

Contributor: Qiwen / Guozhen
Verification status: Passed / Passed with noted limitation
Tag: `v0.4.0`
Commit: `<full or short commit>`

### Added
- ...

### Changed
- ...

### Fixed
- ...

### Verification
- Local launch: Passed
- Imports: Passed
- Tests: X passed
- Eight-page navigation and interactions: Passed
- Streamlit deployment: Passed at the existing URL
```

## Verified unversioned repository history

| Date | Commit | Git author | Verified change | Verification record |
|---|---|---|---|---|
| 2026-11-10 | `345318c` | 张绮纹 | Updated dashboard visuals and added `src/metric_traceability.py` | Commit and file diff verified; no release tag or release checklist recorded |
| 2026-11-05 | `88f3fd7` | 张绮纹 | Updated `dashboard.py` to the latest version | Commit and file diff verified; no release tag or release checklist recorded |
| 2026-11-05 | `84d9da0` | 张绮纹 | Updated dashboard layout/interactions, synthetic runtime tables, and added `src/dashboard_extensions.py` | Commit and file diff verified; no release tag or release checklist recorded |
| 2026-10-27 | `adf63e0` | 张绮纹 | Created the initial deployment repository with the Streamlit app, synthetic tables, runtime dependencies and documentation | Commit and file diff verified; no release tag or release checklist recorded |

Do not assign version numbers to these historical commits unless the team formally decides to tag a specific verified commit. If that happens, add a new release entry explaining that the tag was created later.
