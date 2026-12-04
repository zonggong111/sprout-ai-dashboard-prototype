# Deployment

## Existing Streamlit Community Cloud application

- URL: https://sprout-ai-analytics-prototype.streamlit.app
- Repository: `zonggong111/sprout-ai-dashboard-prototype`
- Connected branch: `main`
- Entry point: `dashboard.py` at repository root
- Validated Python: 3.13
- Runtime dependencies: `requirements.txt`
- Secrets required: none

## Updates

Push an explicitly authorized release to the connected `main` branch. Streamlit Community Cloud detects code and dependency changes automatically. Verify the six-section Main sidebar, mock-data notices, Beta-first Answerability views (outcomes, safety triggers, explicit gap candidates), Operations evaluation/failure/service views, case evidence and source-compatible filtering after the app reloads. Old Beta routes redirect to the related Main sections.

The default renderer imports `src/business_report.py`, `src/business_report.css`, `src/report_model.py`, `src/metric_dictionary.json`, `src/review_dashboard.py`, `src/review_model.py`, `src/ga_assessment.py` and `beta_testing/synthetic-cases.json`. Keep these assets in the release. Main CSVs remain under `outputs/tables/`.

Do not commit source workbooks, credentials, local environments, screenshots, local audit exports or non-runtime output folders. No production data is required.

## Local run and recovery

```bash
python -m streamlit run dashboard.py
```

For the retained legacy UI on macOS/Linux:

```bash
SPROUT_LEGACY_UI=1 python -m streamlit run dashboard.py --server.port 8505
```

The pre-release application remains recoverable at commit `fb1fad0`. Reverting a public deployment requires an explicit release decision; do not reset or force-push the deployment branch.
