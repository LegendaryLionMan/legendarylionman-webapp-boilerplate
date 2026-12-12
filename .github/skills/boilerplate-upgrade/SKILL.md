---
name: boilerplate-upgrade
description: >-
  Check a project's recorded WebApp Boilerplate version against the latest
  upstream release, read the CHANGELOG upgrade notes, apply manifest-classified
  3-way upgrades on a branch, adopt projects that predate lineage tracking, and
  keep the public sibling registry and fleet status current.
---

# Boilerplate Lineage & Upgrade Workflow

Follow the contract in `04. Documentation/BOILERPLATE-UPGRADES.md`. Every command is `python tools/boilerplate_upgrade.py <command>`.

## 1. "What is your boilerplate version vs latest?"

1. Run `python tools/boilerplate_upgrade.py version` (`--json` for tools, `--offline` without network).
2. Report the recorded repo, version, revision, `verified` and `synced_at` of the `boilerplate` block in `project-status.json`, the latest upstream release, and the status (`up-to-date`, `update-available`, `ahead`, `untracked`, `unverified`, `partial`).
3. If the status is `untracked` or the lineage block is non-standard (a list, Portuguese keys, a `v` prefix), offer:
   ```powershell
   python tools/boilerplate_upgrade.py adopt --version <X.Y.Z>
   ```
4. If the status is `unverified` (a *Use this template* copy or an archive: bootstrap could not prove which upstream commit it came from), run `python tools/boilerplate_upgrade.py verify --write`. When nothing matches, show the closest commit and its differing files and ask the owner for the baseline (`adopt --version X.Y.Z --revision <sha>`). Never guess it: `upgrade --apply` refuses an unverified baseline.
5. If the status is `partial`, an earlier `--managed-only` run left merge files pending: finish with `upgrade --apply` (without the flag).

## 2. Applying an Upstream Fix or Enhancement Safely

1. **Read the release notes first**: `python tools/boilerplate_upgrade.py upgrade --check`. Every `### Upgrade notes for derived projects` subsection between the project's version and the target lists manual steps — changes to project-owned files (`site/**`, `pyproject.toml`, `README.md`, stage docs) only arrive this way.
2. **Preview**: `python tools/boilerplate_upgrade.py upgrade --plan`. Confirm that project-owned files appear as skipped and that `src/webapp_starter/...` paths map to `src/<package>/...`.
3. **Apply on a branch** (clean working tree required): `python tools/boilerplate_upgrade.py upgrade --apply`. `--managed-only` leaves `merge` files such as `AGENTS.md`, `ci.yml`, `cli.py` for later: they are written to `pending` and the recorded version does not move until a full apply brings them in. If a project's lineage was advanced by a pre-1.1.x `--managed-only` run, re-plan with `--from <last fully merged X.Y.Z>` (with `--managed-only` too, that release becomes the baseline and the merge files stay `pending` for a later plain apply).
4. **Resolve conflicts** (`<<<<<<< project` … `>>>>>>> boilerplate-new` markers), then record the version: `python tools/boilerplate_upgrade.py adopt --version <X.Y.Z>`.
5. **Do the manual steps** from the upgrade notes, then verify:
   ```powershell
   python -m pytest tests/ -q
   python tools/security_audit.py
   python tools/qa_capture.py   # when UI files changed
   ```
6. Commit, push the `chore/boilerplate-upgrade-vX.Y.Z` branch and open a PR into the default branch.

## 3. Rolling a Common Fix Out to All Siblings (boilerplate maintainers)

1. Fix it here first, with tests, and release it with upgrade notes (`05. Go-Live/RELEASE.md`).
2. Run `python tools/boilerplate_upgrade.py fleet --markdown` to see which siblings lag (`update-available`), record no or unproven lineage (`untracked`, `unverified`, `partial`), cannot be read (`unavailable`), their CI health (`verified`/`failed`/`pending`/`unknown` for the workflow named in `ci_workflow`) and open PRs.
3. In each lagging `derived` sibling follow section 2. For `adopted` siblings without lineage, port the fix by hand from the upgrade notes, or `adopt` first.
4. Keep `tools/siblings.json` current (public repos only; private ones only with the owner's opt-in) and re-render with `python tools/boilerplate_upgrade.py registry --write`.
5. Render the closing **Related repos** section of every sibling README with `python tools/boilerplate_upgrade.py related --repo OWNER/NAME --dir <checkout> --write`; `fleet` lists `missing` or `stale` sections and the weekly `fleet-check` fails on them.
