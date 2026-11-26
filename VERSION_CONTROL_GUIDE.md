# Version Control Guide

This is the working agreement for Qiwen and Guozhen. The goal is simple: work separately, review each other's changes, and keep every meaningful deployed version recoverable.

## Verified repository state

- GitHub: <https://github.com/zonggong111/sprout-ai-dashboard-prototype>
- Current branch: `main`, tracking `origin/main`
- Other branches found: none
- Release tags found: none
- Branch-protection configuration found in the repository: none
- GitHub Actions or pull-request templates found: none
- Streamlit entry point: `dashboard.py`

`main` is the team's deployment branch convention. The repository documentation and handover identify it as the branch used for the existing app, but the actual Streamlit Cloud branch setting is not stored in Git. Verify it once in Streamlit Cloud **Settings** before the first release. Feature branches are work in progress and must not be treated as deployed versions.

## The two-person workflow

```text
main → contributor branch → local checks → push → pull request
                                                ↓
                                      other contributor reviews
                                                ↓
                                    squash merge to main → deploy
                                                ↓
                                  verified milestone → tag/release
```

Rules:

1. Never make planned changes directly on `main`.
2. Use one short-lived branch per change: `qiwen/chart-title` or `guozhen/fix-feedback-filter`.
3. Tell the other contributor what area you are changing, especially before both edit `dashboard.py`.
4. The other contributor reviews the pull request. Do not approve your own change.
5. Merge only after checks pass. Use **Squash and merge** for one clear change on `main`.
6. Create a release only for a verified, meaningful deployed milestone—not for every commit.

## GitHub Desktop steps

### 1. Start from the latest `main`

1. Open the repository in GitHub Desktop.
2. Select **Current Branch → main**.
3. Click **Fetch origin**, then **Pull origin** if offered.
4. Check the **Changes** tab. Stop if it contains work you do not recognise.

Optional terminal equivalent:

```bash
git switch main
git pull --ff-only origin main
git status
```

### 2. Create a feature branch

1. Select **Current Branch → New Branch**.
2. Use `qiwen/short-description` or `guozhen/short-description`.
3. Base it on `main` and click **Create Branch**.

```bash
git switch -c guozhen/short-description
```

### 3. Make and verify the change

1. Edit only the necessary files.
2. Review every file in GitHub Desktop's **Changes** tab.
3. Run the checks in `RELEASE_CHECKLIST.md` that apply to the change.
4. Write a specific commit summary, such as `Clarify Parent Portal heatmap title`.
5. Click **Commit to branch**, then **Publish branch** or **Push origin**.

```bash
git status --short
git diff
git add dashboard.py
git commit -m "Clarify Parent Portal heatmap title"
git push -u origin guozhen/short-description
```

Never use **Discard Changes** on a file unless you are certain the changes are yours and no longer needed.

### 4. Open and review a pull request

1. In GitHub Desktop, click **Create Pull Request**. GitHub opens in the browser.
2. Base: `main`; compare: the feature branch.
3. Describe what changed, why, files/data affected, and checks completed.
4. Request the other contributor as reviewer.
5. The reviewer checks the diff and runs the app when the change affects runtime behaviour.
6. If changes are requested, update the same branch and push again.

Suggested pull-request description:

```text
What changed:
Why:
Synthetic data/files affected:
Checks completed:
Rollback point or risk:
```

### 5. Bring the branch up to date and merge

Before merging, use GitHub Desktop **Fetch origin**. If `main` changed, select **Branch → Update from main** and resolve conflicts line by line. For `dashboard.py`, never accept an entire “ours” or “theirs” file without reviewing it.

After approval, use **Squash and merge** on GitHub. Delete the remote feature branch when the merge is complete. Both contributors then switch to `main` and pull.

## Version numbers and releases

Use pre-1.0 semantic versions:

- `v0.3.1` — patch: bug fix, wording correction, dependency patch, or small visual correction without a new capability.
- `v0.4.0` — minor: new page, metric, interaction, data contract, or substantial stakeholder-visible change.
- `v1.0.0` — only when the team explicitly approves a production-ready scope; this prototype is not there yet.

`v0.3.0` is an example baseline version, not an existing release. No version tags currently exist.

Create a normal commit for each coherent piece of work. Create a release only when:

1. the change is merged to `main`;
2. local and deployment checks pass;
3. the existing Streamlit app works;
4. `CHANGELOG.md` is updated; and
5. the team wants a named rollback point.

See `RELEASE_CHECKLIST.md` for release creation and `ROLLBACK_GUIDE.md` for recovery.

## Optional repository protection

No branch-protection setting can be confirmed from this local repository. With repository-owner permission, consider configuring GitHub so `main` requires a pull request and one approval and blocks force pushes. Do not change permissions or rules without explicit agreement from both contributors/owner.

