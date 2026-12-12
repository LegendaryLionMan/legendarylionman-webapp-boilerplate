# Go-Live & Release Checklist

Use this checklist before tagging and publishing a release to GitHub (`origin`).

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
  ```
- [ ] Visually inspect `04. Documentation/header-banner.png` and `qa_screenshots/*.png` if branding or UI changed.

## 2. SemVer Version Bump & Metadata Sync

Always default to `+1` patch increments (e.g. `v1.0.0 -> v1.0.1`) unless the user decides to jump a major/minor release number; proactively flag when accumulated changes are substantial enough to warrant a larger jump. Synchronize the chosen version across all canonical locations:

- [ ] [`pyproject.toml`](../pyproject.toml) (`version = "X.Y.Z"`)
- [ ] [`src/webapp_starter/__init__.py`](../src/webapp_starter/__init__.py) (`__version__ = "X.Y.Z"`)
- [ ] [`tools/branding.json`](../tools/branding.json) (`"version": "X.Y.Z"`) and re-run `python tools/render_branding.py`
- [ ] [`site/index.html`](../site/index.html) (visible release pill)
- [ ] [`README.md`](../README.md) (release badge and Releases link)
- [ ] [`CHANGELOG.md`](../CHANGELOG.md) (dated `## [vX.Y.Z] - YYYY-MM-DD` section with an `### Upgrade notes for derived projects` subsection — `upgrade --check` shows it to every sibling)
- [ ] Sync all modified skills identically between `.agents/skills/` and `.github/skills/`

## 3. Publish & Verify Release

- [ ] Commit all synced changes cleanly on `main` (or merge verified PR into `main`).
- [ ] Create annotated tag `vX.Y.Z` and push `main` + tag:
  ```powershell
  git tag -a vX.Y.Z -m "Release vX.Y.Z"
  git push origin main --follow-tags
  ```
- [ ] Publish the GitHub Release; `.github/workflows/release.yml` builds and attaches `dist/*-standalone.html` (on the tag push it creates the release with generated notes if none exists yet — polish them with `gh release edit`):
  ```powershell
  gh release create vX.Y.Z --title "vX.Y.Z — <Summary>" --notes "<Release Notes>"
  ```
- [ ] Confirm GitHub Actions CI passes on `main` and record the tag/release URL in `CHANGELOG.md` and `project-status.json`.

## 4. Roll Out to Sibling Projects

- [ ] Run `python tools/boilerplate_upgrade.py fleet --markdown` and, for each `derived` sibling that shows `update-available`, run `upgrade --apply` there and open a PR (skill `boilerplate-upgrade`). Port fixes by hand to `adopted` siblings where they apply.
- [ ] Keep `tools/siblings.json` current and re-render with `registry --write`.
