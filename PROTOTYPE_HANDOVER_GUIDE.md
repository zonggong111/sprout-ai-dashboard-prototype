# Parent Portal & Sprout AI Prototype Handover Guide

**Audience:** Guozhen  
**Purpose:** Run, understand, safely modify, and maintain the existing Streamlit prototype without a live training session.  
**Repository verified:** 10 November 2026

> **Data boundary:** This repository contains synthetic demonstration data only. It is not an approved production-data environment. Do not add real parent data, personal data, HPB internal documents, credentials, tokens, or secrets. Keep the visible dashboard warning: **SYNTHETIC / PROTOTYPE DATA — DEMONSTRATION ONLY**.

## 1. Quick Start

### Verified locations

- Dashboard: <https://sprout-ai-analytics-prototype.streamlit.app>
  - The URL responds, but unauthenticated access currently redirects to Streamlit login. Guozhen needs access to the Streamlit workspace/app.
- GitHub: <https://github.com/zonggong111/sprout-ai-dashboard-prototype>
- Deployment branch convention: `main` (verify once in Streamlit Cloud; this setting is not stored in Git)
- Streamlit entry point: `dashboard.py`
- Validated Python version: **3.13**
- Runtime packages: Streamlit 1.63.0, pandas 3.0.5, Plotly 6.9.0
- Secrets required by the prototype: **none**

The deployment repository is the folder `sprout_ai_dashboard_deploy/` in the current working project. Inside a fresh GitHub clone, the same files appear at the repository top level.

### Prerequisites

Install:

1. Git.
2. Python 3.13.
3. A code editor such as VS Code (optional).
4. Access to the GitHub repository and Streamlit Community Cloud app.

### First local setup

Run these commands in Terminal on macOS/Linux:

```bash
git clone https://github.com/zonggong111/sprout-ai-dashboard-prototype.git
cd sprout-ai-dashboard-prototype
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

On Windows, replace the environment creation/activation commands with:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\activate
```

Open the local address printed by Streamlit, normally `http://localhost:8501`. Stop the server with `Ctrl+C`.

### How the app works

```text
outputs/tables/*.csv
        │
        ▼
dashboard.py ── imports ──► src/dashboard_extensions.py
        │                   src/feedback_analysis.py
        │                   src/metric_traceability.py
        ▼
Streamlit pages, filters, metrics, Plotly charts and case explorer
```

The deployed dashboard reads pre-generated CSVs. It does not call a database, API, AI model, or production monitoring service.

### Version management at a glance

Qiwen and Guozhen should make changes on separate branches, use a pull request, and ask the other person to review before a squash merge to `main`. Treat feature branches as work in progress. Treat `main` as the deployment branch only after confirming that setting in Streamlit Cloud; the Cloud branch setting is not stored in this repository.

Create ordinary commits for coherent work. Create a semantic-version release only for a verified deployed milestone: use a patch such as `v0.3.1` for fixes and a minor version such as `v0.4.0` for a new page, metric, interaction or data contract. Never rewrite shared history to roll back.

Use these companion guides:

- `VERSION_CONTROL_GUIDE.md` — two-person GitHub Desktop and pull-request workflow.
- `CHANGELOG.md` — release record and verified unversioned history.
- `RELEASE_CHECKLIST.md` — required checks and GitHub Release steps.
- `ROLLBACK_GUIDE.md` — safe revert/restoration commits without force-pushing.

## 2. Project Map

Paths below are relative to the GitHub/deployment repository root.

| File or folder | What it controls | Typical reason to edit |
|---|---|---|
| `dashboard.py` | Streamlit entry point, page navigation, filters, metric cards, Plotly charts, layout and inline CSS | Change page text, chart titles, visible metrics, navigation or styling |
| `dashboard.py` → `PAGES` | Eight left-navigation destinations and their descriptions | Rename or reorder a page |
| `dashboard.py` → `OUTPUT_FILES` | Exact CSV files loaded at runtime | Add a new runtime table or diagnose a missing table |
| `dashboard.py` → `main()` | Page dispatch and the main responsive CSS block | Connect a page renderer or adjust global styling |
| `src/dashboard_extensions.py` | Reusable aggregations for portal usage, engagement, topic trends, conversation intensity and illustrative operations | Change a calculation or add a reusable aggregation |
| `src/feedback_analysis.py` | Feedback normalization, multi-select reasons, summaries, matrices and case exports | Change feedback processing while preserving one submission/case correctly |
| `src/metric_traceability.py` | Stable mapping from business metric to page, section, visual ID and status | Add, rename or change the status of a metric |
| `outputs/tables/cleaned/` | Synthetic event and conversation records read by several pages | Replace the demo record-level dataset |
| `outputs/tables/engagement/` | Synthetic engagement KPIs, trends and entry-point outputs | Replace derived usage outputs |
| `outputs/tables/parent_needs/` | Topic, trend, repeated-question and feature-interest outputs | Replace Parent Needs outputs |
| `outputs/tables/feedback/` | Feedback overview, reasons, matrices, case details and link table | Replace Feedback & Quality outputs |
| `outputs/tables/quality/priority_topics.csv` | Synthetic topic-quality supporting output | Replace quality supporting data |
| `requirements.txt` | The three deployment dependencies and pinned versions | Add a package only when runtime code imports it |
| `.gitignore` | Prevents environments, secrets, documents and QA artifacts entering Git | Extend when a new local-only artifact appears |
| `README.md` | Short repository description and local run instructions | Keep onboarding facts current |
| `DEPLOYMENT.md` | Streamlit Community Cloud settings and update notes | Update only when deployment settings change |

The larger working project also contains `main.py`, `scripts/generate_sample_data.py`, pipeline modules and tests. Those development files are intentionally absent from the deployment-only GitHub repository.

## 3. Common Changes

### A. Change a chart title — fully worked example

Example: rename the Parent Portal heatmap title.

1. Create a branch as described in Section 4.
2. Open `dashboard.py`.
3. Find the function `render_portal_usage_section()`.
4. Search for the current exact title:

   ```python
   "Parent Portal page views by weekday and hour"
   ```

5. Change only the first argument passed to `_chart_card(...)`. Do not change `portal_activity_heatmap(events)` unless the calculation must also change.
6. Retain “Parent Portal”, “page views”, and the SGT explanation so readers do not mistake the chart for Sprout conversations or unique users.
7. Start the app and inspect the Parent Portal Reach page at desktop and narrow browser widths.
8. Review the diff:

   ```bash
   git diff -- dashboard.py
   ```

This example changes presentation only; the underlying metric remains unchanged.

### B. Add or modify a metric

Worked example: the existing **Unique Sprout users** metric.

1. In `dashboard.py`, open `render_conversation_signals()`.
2. The current value is calculated from `user_id_anonymised` and placed in the `conversation_signal_metrics` card group.
3. For a label/help-text change, edit only that card entry.
4. For a formula change, first confirm the required source fields exist in the relevant synthetic CSV. Put reusable calculation logic in `src/dashboard_extensions.py`, then import and call it from `dashboard.py`.
5. Update the matching catalogue entry in `src/metric_traceability.py`. The current entry is `SU-06`.
6. Use a candid status:
   - `Shown`: supported by the bundled synthetic data.
   - `Partial`: only part of the intended metric is supported.
   - `Proposed`: illustrative future operational metric.
   - `Requires Validation`: definition or source is not validated.
   - `Out of Scope`: intentionally excluded.
7. Add or update a test in the full working project. Never display a new number by inventing missing source data.

### C. Replace the synthetic demo dataset

There are two separate tasks: generate consistent outputs in the full working project, then copy only runtime CSVs into the deployment repository.

1. Confirm the new inputs are synthetic and contain no private or identifying data.
2. In the full working project, activate its development environment:

   ```bash
   source .venv/bin/activate
   python -m pip install -r requirements-dev.txt
   ```

3. Either regenerate the bundled sample inputs:

   ```bash
   python scripts/generate_sample_data.py
   ```

   or place another approved synthetic GA/conversation dataset in a local input folder.

4. Run the actual pipeline:

   ```bash
   python main.py \
     --ga data/sample/dummy_ga_events.csv \
     --conversations data/sample/dummy_sprout_conversations.csv \
     --no-excel \
     --no-charts
   ```

5. Check the generated `outputs/tables/` files and run the full tests before copying anything.
6. In the deployment repository, replace only the same CSV paths listed by `OUTPUT_FILES` in `dashboard.py`. Keep filenames and column schemas stable. Do not copy Excel files, charts, screenshots, source documents, notebooks or raw inputs.
7. Start Streamlit from inside the deployment repository and check every page. The feedback files must be updated together because overview, reason, matrix, link and case tables must reconcile.

Do not replace the synthetic CSVs with production data merely because the schema matches. Production use requires separate data approval, privacy review, access controls and validated metric definitions.

## 4. Safe Update Process

### Begin without overwriting another person's work

```bash
git switch main
git pull --ff-only origin main
git switch -c guozhen/short-description
git status
```

Use one branch per change. Before editing a file, run `git status` and `git diff` so you do not overwrite uncommitted work belonging to someone else.

### Test locally

For the deployment-only repository:

```bash
python -m streamlit run dashboard.py
```

For the full working project, run the automated suite from its root:

```bash
python -m pytest -q
```

Use `python -m pytest`, not a standalone `pytest` launcher, so the project root is reliably available for `dashboard` and `src` imports.

### Review and commit only intended files

```bash
git status --short
git diff
git add dashboard.py src/metric_traceability.py
git diff --cached
git commit -m "Describe the dashboard change"
```

Adjust the `git add` list to the files actually changed. Never use `git add .` without reviewing the status. Do not commit `.venv/`, secrets, documents, screenshots or unrelated outputs.

Before opening a pull request, incorporate new work safely:

```bash
git fetch origin
git rebase origin/main
python -m streamlit run dashboard.py
git push -u origin guozhen/short-description
```

Resolve conflicts carefully; do not choose “ours” or “theirs” for the entire `dashboard.py` without reviewing both changes. Prefer a pull request and review before merging to `main`.

### Update Streamlit Community Cloud

The existing app is connected to the existing GitHub repository. Do not create a new app.

1. Merge the reviewed branch into `main`.
2. Confirm GitHub `main` contains the expected commit and files.
3. Streamlit Community Cloud should detect the push and rebuild automatically.
4. In Streamlit Cloud, verify repository `zonggong111/sprout-ai-dashboard-prototype`, branch `main`, main file `dashboard.py`, and Python 3.13.
5. Check the build logs and then the existing dashboard URL.

No `.streamlit/secrets.toml` or credentials are required. The repository does not contain a deployment `.streamlit/config.toml`; most dashboard styling is intentionally inline in `dashboard.py`. Access/privacy settings are managed in Streamlit Cloud, not in Git.

## 5. Troubleshooting

| Problem | Short solution |
|---|---|
| `streamlit: command not found` | Activate `.venv`, install `requirements.txt`, then run `python -m streamlit run dashboard.py`. |
| `ModuleNotFoundError: streamlit`, `pandas` or `plotly` | Run `python -m pip install -r requirements.txt` inside the active environment. |
| `ModuleNotFoundError: src` | Run commands from the repository root, where `dashboard.py` and `src/` are siblings. |
| `ImportError: cannot import name 'aggregate_engagement'` | `dashboard.py` and `src/dashboard_extensions.py` are from different revisions. Run `git status`, update both from the same commit, then test `python -c "from src.dashboard_extensions import aggregate_engagement; print('Import OK')"`. |
| Dashboard opens but a section says data is unavailable | Check the exact file path in `dashboard.py` → `OUTPUT_FILES`; confirm the CSV exists, is readable, and retains the expected columns. |
| Port 8501 is already in use | Run `python -m streamlit run dashboard.py --server.port 8502`. |
| Tests cannot import `dashboard` or `src` | Run `python -m pytest -q` from the full working-project root. |
| Cloud build fails after a dependency change | Confirm the package is imported by runtime code, add a pinned compatible version to `requirements.txt`, test in a fresh virtual environment, and read the Streamlit build log. |
| Cloud shows an older version | Confirm the change is on GitHub `main`, compare local `git rev-parse HEAD` with `git rev-parse origin/main`, then reboot the existing app if automatic rebuild did not start. |
| Live URL asks for login | This is the current verified behaviour for unauthenticated access. Ask the Streamlit workspace owner to grant access; do not publish credentials. |

## 6. Final Checklist

After every change, confirm all items below:

1. `git status --short` contains only intended files.
2. The application starts with `python -m streamlit run dashboard.py` and shows no exception.
3. All eight sidebar pages open:
   - Parent Portal Reach
   - Sprout Usage
   - Entry & Journey
   - Topics & Trends
   - Repeated Questions
   - Feedback Overview
   - Explore Feedback Cases
   - Operations & AI Quality
4. Period, date and Day/Week/Month controls work and Reset restores defaults.
5. Charts, tooltips, tables and metric cards render at desktop and narrow widths.
6. Feedback reasons, categories and full cases still work.
7. The visible synthetic/prototype warning remains present.
8. Any metric change is reflected in `src/metric_traceability.py` with an honest status.
9. Synthetic CSV totals and linked feedback tables reconcile.
10. No credentials, private data, local absolute paths or unrelated documents are staged.
11. In the full working project, `python -m pytest -q` passes.
12. Before deployment, review `git diff --cached`; after deployment, check the existing URL and Streamlit logs.

At the time this guide was verified, local `main` and `origin/main` both pointed to commit `345318c5525046787eebdf0e9b24e5d8d1627799`. The handover/version documents created afterward remain uncommitted until the maintainers explicitly approve them.
