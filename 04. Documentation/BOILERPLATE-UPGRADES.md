# Boilerplate Lineage & Upgrade Specification

This boilerplate implements the cross-boilerplate contract it shares with the **M5Stack StopWatch Boilerplate** (`LegendaryLionMan/legendarylionman-m5stack-stopwatch-boilerplate`): every derived project records which boilerplate release it came from, can read what changed upstream, and can apply those changes on a branch without overwriting its own code, docs or branding. When a bug or enhancement is common to all siblings, it is fixed **here first**, released, and then pulled into each sibling with `upgrade --apply`.

All commands run as `python tools/boilerplate_upgrade.py <command>` (the stopwatch boilerplate exposes the same commands through `tools/project.py`).

---

## 1. Lineage Block in `project-status.json`

```json
{
  "name": "Aura Studio",
  "slug": "aura-studio",
  "kind": "project",
  "stage": "00",
  "focus": "…",
  "template_revision": "0123456789abcdef0123456789abcdef01234567",
  "boilerplate": {
    "repo": "LegendaryLionMan/legendarylionman-webapp-boilerplate",
    "version": "1.1.0",
    "revision": "0123456789abcdef0123456789abcdef01234567",
    "synced_at": "2026-12-12"
  }
}
```

| Field | Meaning |
| :--- | :--- |
| `repo` | `<owner>/<name>` of the upstream boilerplate |
| `version` | SemVer of the boilerplate release last synced (`1.1.0`; a leading `v` is tolerated) |
| `revision` | Full commit SHA of that boilerplate state |
| `synced_at` | ISO date of bootstrap, adoption or the last upgrade |

`tools/bootstrap.py` writes this block. The reader also accepts a **list** of such blocks (a project built from several boilerplates, e.g. web app + StopWatch) and Portuguese keys (`repositorio`, `versao`, `revisao`); `adopt` rewrites the entry for this boilerplate in the standard form and keeps the others.

---

## 2. Manifest (`tools/boilerplate-manifest.json`)

| Tier | Applied by `upgrade --apply` | Examples |
| :--- | :--- | :--- |
| `project_owned` (evaluated first) | **Never** | `project-status.json`, `README.md`, `CHANGELOG.md`, `pyproject.toml`, `site/**`, `00.`–`03.` stage folders, `TECHNICAL.md`, `USER_MANUAL.md`, banner, `qa_screenshots/**`, `tools/siblings.json` |
| `managed` | 3-way merge | `tools/*.py`, `src/webapp_starter/{paths,mmx,__main__}.py`, skills, `.github/` templates, `dependabot.yml`, policy docs |
| `merge` | 3-way merge, skipped with `--managed-only` | `AGENTS.md`, `.gitignore`, `ci.yml`, `release.yml`, `bundler.py`, `cli.py`, shared tests, `RELEASE.md` |
| unclassified | Never (reported) | anything not matched |

`upstream_reference` lists files that name the upstream boilerplate on purpose (this engine, the manifest, the registry, the upgrade skills, `fleet-check.yml`); bootstrap and upgrade never rename identifiers inside them. `tests/test_boilerplate_upgrade.py` fails if a tracked file is left unclassified.

Patterns use POSIX paths: exact paths, `prefix/**`, and globs.

---

## 3. How an Upgrade Is Applied

1. Upstream tags and `main` are fetched into `refs/boilerplate/tags/*` and `refs/boilerplate/main`, **never** into the project's own `refs/tags/*` — a sibling's own `v1.0.0` release cannot collide with the boilerplate's `v1.0.0`.
2. The diff between the recorded revision (or version tag) and the target tag is grouped by the target's manifest.
3. Each `managed` / `merge` file is merged on its own with `git merge-file`: the base and new upstream versions are first renamed exactly as `tools/bootstrap.py` renamed the project (`src/webapp_starter/` → `src/<package>/`, `webapp_starter` → `<package>`, `WEBAPP_STARTER` → `<PACKAGE>`, `webapp-starter` → `<slug>`, `WebApp Starter` → `<name>`, upstream repo → project repo).
   - unchanged locally → replaced by the new upstream file;
   - changed on both sides → merged, with conflict markers where edits overlap;
   - deleted locally or modified locally but deleted upstream → kept as the project has it;
   - binary changed on both sides → kept and reported as a conflict;
   - line endings follow the working copy, so a CRLF checkout (`core.autocrlf=true`) does not turn every line into a conflict.
4. The work happens on `chore/boilerplate-upgrade-vX.Y.Z` (clean tree required). Without conflicts the lineage block is updated; with conflicts resolve them, then record the version with `adopt --version X.Y.Z`.

---

## 4. Changelog Convention

Every release section (`## [vX.Y.Z] - YYYY-MM-DD`) in `CHANGELOG.md` carries:

```markdown
### Upgrade notes for derived projects
- What changed for siblings, manual steps for project-owned files, commands to run afterwards.
```

`upgrade --check` prints these notes for every release between the project's version and the target. Changes to `project_owned` files (for example `site/` or `pyproject.toml`) reach siblings **only** through these notes.

---

## 5. Command Contract

| Command | Behavior |
| :--- | :--- |
| `version [--offline] [--json]` | Recorded lineage vs latest release (`gh release view`, fallback `git ls-remote --tags`): `up-to-date`, `update-available`, `ahead`, `untracked`, `offline`, `remote-unavailable`. |
| `adopt --version X.Y.Z [--revision SHA]` | Record a baseline in a project that predates lineage tracking; resolves the tag's commit when `--revision` is omitted. |
| `upgrade --check [--to X.Y.Z]` | CHANGELOG entries and upgrade notes since the recorded version. |
| `upgrade --plan [--to X.Y.Z]` | Changed files by tier, with the local (renamed) path of each. |
| `upgrade --apply [--to X.Y.Z] [--branch NAME] [--managed-only]` | Merge on a new branch as described in section 3; exit code `1` when conflicts remain. |
| `fleet [--markdown\|--json] [--discover] [--fail-on-drift]` | Every sibling of `tools/siblings.json`: app release, lineage, status vs latest, last CI on the default branch, open PRs, branch protection, Pages. `--discover` lists public repos of the owner that record this boilerplate but are not registered. |
| `registry --check\|--write` | Render the README showcase and `04. Documentation/PROJECTS.md` from `tools/siblings.json`. |
| `related --repo OWNER/NAME --dir PATH --check\|--write` | Render the closing `Related repos` section of that sibling's `README.md` (boilerplate plus the other siblings) between `<!-- related-repos:start -->` and `<!-- related-repos:end -->`; line endings of the working copy are kept. |

---

## 6. Project Registry & Fleet Check

- `tools/siblings.json` is the single source of the registry (privacy rule: public repositories only, private ones only with the owner's opt-in). Relations are `derived` (bootstrap lineage) and `adopted` (pre-boilerplate or structure-only reference).
- `.github/workflows/fleet-check.yml` runs `fleet --markdown --fail-on-drift` every Monday and on demand, in this repository only, and writes the table to the run summary. A red run means a **derived** sibling lags behind the latest release or records no lineage, or a sibling's `Related repos` section is `missing` or `stale`.
- Every registered sibling ends its README with a `Related repos` section (`related --repo OWNER/NAME --dir <checkout> --write`) so that each project points back to the boilerplate and to the other siblings. The block is generated, never hand-edited.

---

## 7. Upstream Learning Loop

A fix or improvement found in a sibling that benefits every sibling goes **upstream first** (skill `boilerplate-contribute`): generalize it, open a `learn/<topic>` PR here (or a `Boilerplate Learning Proposal` issue), release it with upgrade notes, then roll it out with `upgrade --apply` in each sibling (skill `boilerplate-upgrade`).
