# Release Checklist

Use this checklist for a meaningful deployed milestone. A normal commit or pull request does not require a GitHub Release.

## 1. Scope and Git safety

- [ ] The work is on a Qiwen/Guozhen feature branch, not directly on `main`.
- [ ] The other contributor reviewed and approved the pull request.
- [ ] `git status --short` contains only intended files.
- [ ] The diff contains no HPB working documents, screenshots, raw files or unrelated artifacts.
- [ ] `CHANGELOG.md` has an entry for the proposed version.
- [ ] The version follows the convention: patch `v0.3.1`; new capability/data contract `v0.4.0`.

## 2. Local runtime checks

From the repository root with the virtual environment active:

```bash
python -c "from src.dashboard_extensions import aggregate_engagement; from src.metric_traceability import metric_traceability; print('Import OK', len(metric_traceability()))"
python -m streamlit run dashboard.py
```

- [ ] Import check succeeds.
- [ ] Streamlit starts without an exception.
- [ ] The visible warning remains: **SYNTHETIC / PROTOTYPE DATA — DEMONSTRATION ONLY**.
- [ ] Period, date, granularity and Reset controls work.
- [ ] All eight pages open:
  - Parent Portal Reach
  - Sprout Usage
  - Entry & Journey
  - Topics & Trends
  - Repeated Questions
  - Feedback Overview
  - Explore Feedback Cases
  - Operations & AI Quality
- [ ] Charts, metric cards, tooltips and tables render at desktop and narrow widths.
- [ ] Feedback reason/category filters and full case details work.

## 3. Tests and data consistency

The deployment-only repository currently does not track the test suite. Run it from the full working project before copying/releasing runtime changes:

```bash
python -m pytest -q
```

- [ ] All existing tests pass; record the count in `CHANGELOG.md` and the pull request.
- [ ] Every CSV loaded by `dashboard.py` → `OUTPUT_FILES` exists or is intentionally optional.
- [ ] Updated feedback overview, reason, matrix, link and case CSVs reconcile and were changed together.
- [ ] All runtime data remains synthetic and has no real user information.
- [ ] Proposed operational figures remain clearly illustrative, not production telemetry or billing.
- [ ] Metric additions/changes are reflected in `src/metric_traceability.py` with an honest status.

## 4. Secrets and dependency checks

- [ ] No `.env`, `.streamlit/secrets.toml`, credentials, API keys, tokens, private keys or passwords are staged.
- [ ] No absolute local paths such as `/Users/...` appear in runtime code/data.
- [ ] Any new package is genuinely imported at runtime and pinned in `requirements.txt`.
- [ ] A clean environment can install `requirements.txt` and start the app.

Helpful review commands:

```bash
git status --short
git diff --cached
git grep -n '/Users/' -- dashboard.py src outputs requirements.txt
git ls-files | sort
```

## 5. Merge and Streamlit deployment

- [ ] Pull request is approved and checks are recorded.
- [ ] Pull request is squash-merged to `main`.
- [ ] Local `main` is pulled and matches `origin/main`.
- [ ] Streamlit Cloud is confirmed to use repository `zonggong111/sprout-ai-dashboard-prototype`, branch `main`, file `dashboard.py`, and Python 3.13.
- [ ] The existing app rebuild completes successfully.
- [ ] The existing URL loads for an authorised user and the eight pages still work.
- [ ] Build/runtime logs contain no exception.

The Streamlit Cloud branch and GitHub branch-protection rules are not stored in this repository; verify them in the respective web settings.

## 6. Create the GitHub Release

Create a release only after the deployed verification above.

1. Open GitHub → **Releases** → **Draft a new release**.
2. Choose **Create new tag** and enter the approved version, for example `v0.3.1` or `v0.4.0`.
3. Target the verified merge commit on `main`.
4. Use the same version as the release title.
5. Add a short description:

   ```text
   Summary: <one sentence>
   Main changes: <2–4 bullets>
   Verification: local launch, imports, tests and deployed eight-page check passed
   Data: synthetic prototype data only
   Known limitations: <none or concise list>
   ```

6. Do not attach source documents, secrets, raw data or QA screenshots. GitHub automatically provides source archives.
7. Publish the release and verify the tag appears under **Releases** and **Tags**.
8. Add the final tag/commit and verification result to `CHANGELOG.md` in the next documentation commit if it was not already included.

