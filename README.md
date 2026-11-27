# Sprout AI synthetic dashboard

This repository contains a deployment-only Streamlit prototype using synthetic
demonstration data. It contains no production data and requires no credentials,
API keys, database, or external service.

The visible dashboard warning must remain in place:

> SYNTHETIC / PROTOTYPE DATA — DEMONSTRATION ONLY

## Run locally

Python 3.13 is the validated runtime.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run dashboard.py
```

On Windows, activate the environment with `.venv\Scripts\activate`.

## Runtime structure

- `dashboard.py` is the Streamlit entry point.
- `src/beta_testing.py` packages the static Beta Testing assets into an isolated Streamlit component.
- `beta_testing/` contains the synthetic two-page, Power BI-first Beta Analytics proposal: Parent Needs & Answerability, and Agent Performance & Failure Insights.
- `BETA_SOURCE_SCHEMA_AUDIT.md`, `BETA_METRIC_DEFINITIONS.md`, `BETA_POWERBI_DATA_MODEL.md`, `BETA_ANALYTICS_POWERBI_BUILD_GUIDE.md` and `BETA_POWERBI_COMPONENT_PARITY_AUDIT.md` document the source audit and native Power BI implementation contract.
- `BETA_ANALYTICS_POWERBI_BUILD_GUIDE.md` specifies the proposed model, measures, native visuals, coordinates and interactions for rebuilding the proposal in Power BI.
- `MAIN_DASHBOARD_POWERBI_BUILD_SPEC.md` inventories the original eight analytical groups and maps them into five integrated Main Dashboard pages with native Power BI visuals and interactions.
- `src/feedback_analysis.py` provides the dashboard's feedback transformations.
- `outputs/tables/` contains only the synthetic CSV tables read by the Main Dashboard.
- The Beta Analytics browser proposal uses synthetic question/evaluation examples only. Failure-only workbook aggregates are documented separately and are neither displayed nor linked to synthetic cases.
- `requirements.txt` contains only deployed Python dependencies.
- `DEPLOYMENT.md` contains Streamlit Community Cloud instructions.

The app resolves data paths from the directory containing `dashboard.py`, so it
does not depend on the current working directory or files outside this folder.

## Navigation

The sidebar provides two top-level sections:

- **Main Dashboard** retains the existing Streamlit analytics pages and filters.
- **Beta Testing** opens the self-contained synthetic visual proposal. Its two analytical pages, slicers, native-visual equivalents, one-click evidence filtering and wrapped question-level evidence tables run entirely from repository-local assets.
