# Parent Portal & iSprout AI synthetic analytics dashboard

Six-section Streamlit prototype for Parent Portal and iSprout AI analytics. The application uses synthetic demonstration data only, requires no API keys, and does not connect to production systems.

**Live application:** https://sprout-ai-analytics-prototype.streamlit.app

The visible **MOCK DATA — FOR DESIGN REVIEW** notice must remain in place. Do not add real parent data, credentials, source workbooks or internal source documents to this deployment repository.

## Current priority

Beta analysis and Beta-related development take priority through December, ahead of the expected early-January GA setup. Online views default to synthetic Beta examples. Private workbook analysis remains local and is not deployed. Current synthetic examples follow the Beta 2 framework: Information and Recommendation use Accuracy/Quality; Guardrail uses Safety. Inapplicable criteria display N/A. Historical workbook reconciliation remains pending and no historical counts are published.

## Report pages

Main Dashboard: Portal Reach & Engagement; iSprout AI Usage & Journey; Parent Needs; Parent Feedback; Can iSprout AI Answer Parents' Questions?; Operations & AI Quality.

Beta navigation is consolidated into Main. Legacy Beta URLs redirect to the related Main section. Operations contains Evaluation performance, Failure investigation and Service operations subpages. Manual quality checks remain KIV pending Post-Ops.

Earlier refinement notes are archived iterations. The current in-app Metric Dictionary and deploy-safe configuration define the runtime. Internal source assessments and acceptance materials are kept outside this repository.

The report uses a fixed 1440 × 810 canvas with uniform Fit to Page scaling. Native chart and matrix selections filter compatible case records. Long evidence remains accessible through internal tables and dedicated case details. Separate GA, conversation-log and Beta populations retain their own denominators. Proposed classifications and illustrative operational metrics remain labelled.

Portal Feature Usage switches page views, mock active users, views per active user and engagement per active user. Returning users remain unavailable without a recorded returning flag. Sequential journey events do not imply successful delivery. Primary answer outcomes retain partial answers; safety triggers, refusals and potential gaps are independent signals. Performance uses weighted applicable Pass+Fail checks, calendar Day/Week/Month, orange provisional references, explicit coverage and same-source before/after comparison. Judge, Human and Lead findings remain separate; operational manual review is KIV.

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
- Current evaluation examples: `src/beta_framework.py`; applicability, issue labels and provisional targets: `src/beta_framework_config.json`. Earlier synthetic fixtures remain available for recovery.
- Current metric dictionary: `src/master_catalog.py` and the in-app Metric Dictionary; earlier lineage metadata is retained for recovery.
- Main calculation helpers and the 18 synthetic CSV tables are retained.
- Streamlit Cloud tracks this repository's `main` branch. See [DEPLOYMENT.md](DEPLOYMENT.md).

The earlier HTML Beta renderer and original Main UI remain available for recovery. On macOS/Linux:

```bash
SPROUT_LEGACY_UI=1 python -m streamlit run dashboard.py --server.port 8505
```

The prior deployment is recoverable at commit `fb1fad0`. Earlier build guides describe historical iterations; the running report and in-app source dictionary define the current prototype. Local screenshots, original workbooks and audit exports are excluded from the deployment.

Presentation explanations are maintained separately in `src/presentation_help.py`. Chart information buttons open persistent native information panels; KPI and filter help uses short business explanations. Technical formulas and source requirements remain in the Metric Dictionary. Returning-user data are not inferred, and feature page-view values remain unavailable when coverage is not established.
