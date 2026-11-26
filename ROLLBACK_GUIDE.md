# Rollback Guide

Rollback should create a new, reviewed commit on top of shared history. Never rewrite `main`, force-push, or move/delete an existing release tag.

## First decide what failed

1. Record the symptom and current deployed commit.
2. Check Streamlit logs and confirm whether the problem is code, dependency, or synthetic data.
3. Identify the last verified release/tag. If no tag exists, use a verified commit only after both contributors agree.
4. Tell the other contributor that a rollback branch is being prepared.

No release tags currently exist, so the first approved release will create the first formal rollback point.

## Option A — Revert the bad change (preferred)

Use when one recent merged pull request/commit caused the issue. Reverting preserves all other later work.

### GitHub/GitHub Desktop

1. On GitHub, open the merged pull request. If **Revert** is available, use it to create a new revert pull request.
2. Otherwise, in GitHub Desktop switch to `main`, fetch/pull, then create `rollback/revert-short-description`.
3. Open **History**, right-click the bad commit, and select **Revert Changes in Commit**.
4. Review the generated changes, run `RELEASE_CHECKLIST.md`, push the branch and open a pull request.
5. The other contributor reviews before merge to `main`.

Terminal equivalent:

```bash
git switch main
git pull --ff-only origin main
git switch -c rollback/revert-bad-change
git revert <bad-merge-or-squash-commit>
python -m streamlit run dashboard.py
git push -u origin rollback/revert-bad-change
```

Do not run `git reset --hard` or force-push shared `main`.

## Option B — Restore runtime files from a release/tag

Use when several later changes must be removed and a known release is the desired state. This still creates a new restoration commit; it does not move `main` backwards.

1. Confirm the tag and inspect the difference:

   ```bash
   git fetch --tags origin
   git show --stat v0.3.1
   git diff --stat v0.3.1..main
   ```

2. Create a branch from the current `main`:

   ```bash
   git switch main
   git pull --ff-only origin main
   git switch -c rollback/restore-v0.3.1
   ```

3. Restore only the required runtime paths from the tag:

   ```bash
   git restore --source v0.3.1 -- dashboard.py src requirements.txt outputs/tables
   git status --short
   git diff
   ```

4. Keep newer documentation/security corrections when they are still valid. Do not restore unrelated files automatically.
5. Run imports, local launch, tests, all-page checks, data/secrets checks and deployment verification.
6. Commit and push the rollback branch, then open a pull request:

   ```bash
   git add dashboard.py src requirements.txt outputs/tables
   git commit -m "Restore runtime to v0.3.1"
   git push -u origin rollback/restore-v0.3.1
   ```

7. After review, merge to `main`. Streamlit should deploy the new restoration commit.

## After rollback

1. Verify the existing Streamlit URL and logs.
2. Add a `CHANGELOG.md` entry explaining the rollback and verification.
3. Create a new patch release, for example `v0.3.2`; do not reuse or move `v0.3.1`.
4. Keep the failed release and tag for auditability.
5. Open a separate feature branch for the corrected change.

## Emergency note

If the live app is unusable, an authorised Streamlit owner may temporarily reboot or stop the existing app while the rollback pull request is prepared. That operational action does not replace the Git rollback and must not involve creating a new app or exposing credentials.

