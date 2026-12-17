# Go-Live & Release Checklist

Set up a new repository once with section 0; after that, every merged pull request is released automatically (section 2).

## 0. One-Time GitHub Setup (New Repository)

> [!WARNING]
> Only the repository owner should create or enter `RELEASE_TOKEN` on GitHub. Never paste tokens into chats, issues, or tracked files.

Do this once, right after creating the repository on GitHub (it works from a phone browser too).

1. **Protect the default branch** — Settings → Branches → *Add branch protection rule* for `main` (or `master`): *Require a pull request before merging* (0 approvals), *Require status checks to pass* with *Require branches to be up to date*, the CI job names as required checks (here: `verify (ubuntu-latest, py3.11)`, `verify (ubuntu-latest, py3.13)`, `verify (windows-latest, py3.13)`, `browser E2E (Playwright, Chromium)`; in the boilerplate itself also `generated app (studio, py3.13)` and `generated app (plain without MiniMax, py3.11)`), and *Do not allow bypassing the above settings*.
2. **Give the release workflow the owner's token** — one fine-grained personal access token serves all of the owner's repositories:
   - First repository: create it at <https://github.com/settings/personal-access-tokens/new> → *Only select repositories* → the repository → Repository permissions **Contents**, **Pull requests** and **Workflows**: *Read and write*. Copy it (GitHub shows it once).
   - Later repositories: open the existing token at <https://github.com/settings/personal-access-tokens>, add the new repository under *Repository access* and save (the value stays the same; if you no longer have it, *Regenerate token* and update the secret in every repository).
   - Save it as the repository secret **`RELEASE_TOKEN`**: Settings → Secrets and variables → Actions → *New repository secret* (or `gh secret set RELEASE_TOKEN -R <owner>/<repo>`, which asks for the value without echoing it). A repository secret, not an environment secret: the workflow reads it without an environment, and personal accounts have no secrets shared between repositories.
   - Check: `gh secret list -R <owner>/<repo>` lists `RELEASE_TOKEN` (the value is never shown).
3. **Fallback without the token** — Settings → Actions → General → *Workflow permissions* → *Allow GitHub Actions to create and approve pull requests*. The release workflow then opens the release pull request with `GITHUB_TOKEN`, warns, and GitHub holds its checks until the owner clicks *Approve and run workflows* on every release.
4. **When the token expires** — releases fall back to step 3 (the run shows a warning). Regenerate the token and update `RELEASE_TOKEN` in every repository listed on the token.

## 1. Repository & Hygiene Readiness

- [ ] Confirm Git branch (`main`), remote (`origin`), author, and clean `git status` (zero stray files at repo root — see [`04. Documentation/STRUCTURE-POLICY.md`](../04.%20Documentation/STRUCTURE-POLICY.md)).
- [ ] Confirm `project-status.json` reflects the release stage and focus.
- [ ] Confirm all open defects in [`03. Testing/BUG_REPORT.md`](../03.%20Testing/BUG_REPORT.md) are resolved or explicitly deferred.
- [ ] Run the full mandatory verification loop and log evidence in [`03. Testing/TESTING.md`](../03.%20Testing/TESTING.md):
  ```powershell
  python -m webapp_starter.cli status
  python -m webapp_starter.cli doctor
  python -m webapp_starter.cli build
  python -m pytest tests/ -q
  python tools/qa_capture.py
  python tools/security_audit.py
  python tools/security_gate.py --profile webapp --offline --fail-on high
  ```
- [ ] Visually inspect `04. Documentation/header-banner.png` and `qa_screenshots/*.png` if branding or UI changed.

## 2. Release on Merge

```mermaid
flowchart LR
    PR["Merge feature PR to main"] --> Auto["auto-release.yml\nbump files & CHANGELOG"]
    Auto --> RelPR["release/vX.Y.Z PR\nrequired CI checks"]
    RelPR --> Tag["Tag vX.Y.Z on merge SHA"]
    Tag --> Gate["release.yml\nverify + security-gate (SHA bound)"]
    Gate --> Pub["Publish GitHub Release\nbundle + SBOM + attestation"]
```

Every pull request merged into the default branch publishes a release: fewer than 5 pull requests in the release → patch (`v1.4.2` → `v1.4.3`), 5 or more → minor (`v1.4.3` → `v1.5.0`); the major number changes only with the owner's approval (Actions → *Release on merge* → Run workflow → `bump: major`).

`.github/workflows/auto-release.yml` + `tools/auto_release.py` (managed, identical in every repository) do it after each merge, driven by the project's `tools/release.json`: they count the pull requests since the last tag, bump every configured version field, move `CHANGELOG.md` `[Unreleased]` into the dated section with a **Pull requests** list, run the project's `after_bump` commands, open the `release/vX.Y.Z` pull request, wait for its required checks, merge it, tag the merge commit and start the `publish` workflows. CI's step *Versions are bumped only by the release workflow* (`auto_release.py guard`) fails any other pull request that changes the version, so the rule holds for every harness, LLM and person. Repository needs: default branch protected with required checks, and Actions → General → *Allow GitHub Actions to create and approve pull requests* on. The release pull request is opened with the repository secret `RELEASE_TOKEN` (the owner's fine-grained personal access token: Contents, Pull requests and Workflows read and write), so its checks run like those of any pull request; without it GitHub holds them on every release until the owner clicks *Approve and run workflows*.

| Event | What happens |
| :--- | :--- |
| PR merged into `main` | *Release on merge* picks the bump (1–4 PRs → patch, 5+ → minor), updates the files listed in [`tools/release.json`](../tools/release.json) (`pyproject.toml`, `src/webapp_starter/__init__.py`, `tools/branding.json`, `site/index.html`, `README.md`) and `CHANGELOG.md`, and opens `release: vX.Y.Z` |
| Release PR checks pass | The workflow merges it, tags `vX.Y.Z` on the merge commit and starts `release.yml` on that tag. `release.yml` checks the tag against every version field and the CHANGELOG (`auto_release.py check-tag`), runs the non-browser tests at that commit, then creates the GitHub Release with `dist/*-standalone.html`. It runs only by dispatch: pushing a tag or publishing a release by hand starts nothing. To rebuild an asset, run *Release* with an existing `vX.Y.Z` tag |
| Major release | Only with the owner's approval: **Actions → Release on merge → Run workflow → bump: major** |

In each pull request:

- [ ] Describe the change under `## [Unreleased]` in [`CHANGELOG.md`](../CHANGELOG.md), with an `### Upgrade notes for derived projects` subsection when siblings must act (`upgrade --check` shows it to every sibling).
- [ ] Do **not** change version numbers, push tags or run `gh release create` — CI rejects a pull request that changes the version.
- [ ] Sync all modified skills identically between `.agents/skills/` and `.github/skills/`.

## 3. After the Merge

- [ ] *Release on merge*, the `release: vX.Y.Z` pull request and *Release* succeeded; the release has its notes and `dist/*-standalone.html`.
- [ ] If the run failed (a held or failed check, a conflict), fix the cause and run *Release on merge* again by hand (`bump: auto`); a release that was merged but not tagged is finished by the next run.
- [ ] Pull `main` before starting new work.

## 4. Roll Out to Sibling Projects

- [ ] Run `python tools/boilerplate_upgrade.py fleet --markdown` and, for each `derived` sibling that shows `update-available`, run `upgrade --apply` there and open a PR (skill `boilerplate-upgrade`). Port fixes by hand to `adopted` siblings where they apply.
- [ ] Keep `tools/siblings.json` current and re-render with `registry --write`.
