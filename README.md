# Sprout AI synthetic analytics dashboard

Seven-page Streamlit prototype for Parent Portal and Sprout AI analytics. The application uses synthetic demonstration data only, requires no API keys, and does not connect to production systems.

**Live application:** https://sprout-ai-analytics-prototype.streamlit.app

The visible **MOCK DATA — FOR DESIGN REVIEW** notice must remain in place. Do not add real parent data, credentials, source workbooks or internal source documents to this deployment repository.

## Report pages

Main Dashboard: Portal Reach & Engagement; Sprout Usage & Journey; Parent Needs; Feedback & Quality; Operations & AI Quality.

Beta Analytics: Parent Needs & Answerability; Agent Performance & Failure Insights.

The report uses a fixed 1440 × 810 canvas with uniform Fit to Page scaling. Native chart and matrix selections filter compatible case records. Long evidence remains accessible through internal tables and dedicated case details. Separate GA, conversation-log and Beta populations retain their own denominators. Proposed classifications and illustrative operational metrics remain labelled.

## Run locally

Python 3.13 is the validated runtime.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

On Windows activate the environment with `.venv\Scripts\activate`.

## Runtime and deployment

- Entry point: `dashboard.py`.
- Current renderer: `src/business_report.py` and `src/business_report.css`.
- Case model: `src/report_model.py`; synthetic fixture: `beta_testing/synthetic-cases.json`.
- Metric lineage and proposed-source status: `src/metric_dictionary.json` and the in-app Metric Dictionary.
- Main calculation helpers and the 18 synthetic CSV tables are retained.
- Streamlit Cloud tracks this repository's `main` branch. See [DEPLOYMENT.md](DEPLOYMENT.md).

The earlier HTML Beta renderer and original Main UI remain available for recovery. On macOS/Linux:

```bash
SPROUT_LEGACY_UI=1 python -m streamlit run dashboard.py --server.port 8505
```

The prior deployment is recoverable at commit `fb1fad0`. Earlier build guides describe historical iterations; the running report and in-app source dictionary define the current prototype. Local screenshots, original workbooks and audit exports are excluded from the deployment.
