# Parent Portal & iSprout AI synthetic analytics dashboard

Six-section Streamlit prototype for Parent Portal and iSprout AI analytics. The application uses synthetic demonstration data only, requires no API keys, and does not connect to production systems.

**Live application:** https://sprout-ai-analytics-prototype.streamlit.app

The visible **MOCK DATA — FOR DESIGN REVIEW** notice must remain in place. Do not add real parent data, credentials, source workbooks or internal source documents to this deployment repository.

## Current priority

Beta analysis and Beta-related development take priority through December, ahead of the expected early-January GA setup. Online views default to synthetic Beta examples. Private workbook analysis remains local and is not deployed. See [December Beta refinement](BETA_DECEMBER_REFINEMENT.md) for supported fields, rubric applicability, counting rules and remaining requirements.

## Report pages

Main Dashboard: Portal Reach & Engagement; iSprout AI Usage & Journey; Parent Needs; Feedback & Quality; Can iSprout AI Answer Parents' Questions?; Operations & AI Quality.

Beta navigation is consolidated into Main. Legacy Beta URLs redirect to the related Main section. Operations contains Evaluation performance, Failure investigation and Service operations subpages. Manual quality checks remain KIV pending Post-Ops.

See [4 December refinement and confirmation register](REVIEW_REFINEMENT_20261204.md) and [GA mapping assessment](GA_MAPPING_REVIEW_20261204.md).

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
