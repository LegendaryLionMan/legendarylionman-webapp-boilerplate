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
    "synced_at": "2026-12-12",
    "verified": true
  }
}
```

| Field | Meaning |
| :--- | :--- |
| `repo` | `<owner>/<name>` of the upstream boilerplate |
| `version` | SemVer of the boilerplate release last synced (`1.1.0`; a leading `v` is tolerated) |
| `revision` | Full commit SHA of that boilerplate state |
| `synced_at` | ISO date of bootstrap, adoption or the last upgrade |
| `verified` | `true` when `revision` is proven to be the upstream commit the project's managed files came from; `false` when it is not (the revision is then empty); absent in blocks written before 1.1.x (trusted as before) |
| `source_revision` | Optional: the `HEAD` of the checkout bootstrap ran in, kept for the record even when it is not an upstream commit |
| `pending` | Optional: `{version, revision, paths}` left by `upgrade --apply --managed-only` — the merge files of that release still owed. `version`/`revision` do not move until a full apply clears it |

**How bootstrap proves the revision.** It records `verified: true` only when the checkout's `HEAD` is the upstream tag's commit, or the checkout is a clone of the boilerplate (`origin` is the upstream) and `HEAD` is on one of its remote branches. A *Use this template* copy starts with a new first commit, and a downloaded archive has no Git at all: bootstrap then records `verified: false` with an empty `revision`, and never puts the tag's commit in its place. After the first commit, run `verify --write` (section 5): it compares the managed files with every upstream commit from the recorded version's tag to the next release, picks the oldest one that matches, and records it. If none matches — the project already changed a managed file — it shows the closest commit and the differing files; record the baseline you know with `adopt --version X.Y.Z --revision <sha>`. `upgrade --apply` refuses an unverified baseline, because a wrong base turns upstream changes into silent overwrites.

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

```mermaid
flowchart LR
    Ver["version\ncompare lineage"] --> Check["upgrade --check\nread CHANGELOG notes"]
    Check --> Plan["upgrade --plan\nclassify tiers"]
    Plan --> Apply["upgrade --apply\n3-way merge on branch"]
    Apply --> Verify["verify locally & open PR"]
```

1. Upstream tags and `main` are fetched into `refs/boilerplate/tags/*` and `refs/boilerplate/main`, **never** into the project's own `refs/tags/*` — a sibling's own `v1.0.0` release cannot collide with the boilerplate's `v1.0.0`.
2. The diff between the recorded revision (or version tag) and the target tag is grouped by the target's manifest.
3. Each `managed` / `merge` file is merged on its own with `git merge-file`: the base and new upstream versions are first renamed exactly as `tools/bootstrap.py` renamed the project (`src/webapp_starter/` → `src/<package>/`, `webapp_starter` → `<package>`, `WEBAPP_STARTER` → `<PACKAGE>`, `webapp-starter` → `<slug>`, `WebApp Starter` → `<name>`, upstream repo → project repo).
   - unchanged locally → replaced by the new upstream file;
   - changed on both sides → merged, with conflict markers where edits overlap;
   - deleted locally or modified locally but deleted upstream → kept as the project has it;
   - binary changed on both sides → kept and reported as a conflict;
   - line endings follow the working copy, so a CRLF checkout (`core.autocrlf=true`) does not turn every line into a conflict.
4. The work happens on `chore/boilerplate-upgrade-vX.Y.Z` (clean tree required). Without conflicts the lineage block is updated; with conflicts resolve them, then record the version with `adopt --version X.Y.Z`.
5. **`--managed-only`** applies the `managed` files and writes the release's `merge` files to `pending`; `version` reports `partial` until a later `upgrade --apply` (without the flag) brings them in, clears `pending` and moves `version`/`revision`. Running the full apply again afterwards is a no-op.
6. **Recovering an overstated lineage.** Before 1.1.x, `--managed-only` moved `version` to the target even though merge files were skipped, so a later plan never showed them again. If that happened, re-plan from the release you really merged everything from: `upgrade --plan --from X.Y.Z`, then `upgrade --apply --from X.Y.Z`. Files already applied come out `unchanged`. Adding `--managed-only` to the `--from` apply records `X.Y.Z` as the baseline with the merge files as `pending`, and a later plain `upgrade --apply` brings them in.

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
| `version [--offline] [--json]` | Recorded lineage vs latest release (`gh release view`, fallback `git ls-remote --tags`): `up-to-date`, `update-available`, `ahead`, `untracked`, `unverified` (baseline not proven), `partial` (merge files pending), `offline`, `remote-unavailable`. |
| `adopt --version X.Y.Z [--revision SHA]` | Record a baseline you vouch for (`verified: true`); resolves the tag's commit when `--revision` is omitted. |
| `verify [--revision SHA] [--write] [--json]` | Find the oldest upstream commit, from the recorded version's tag to the next release, whose managed files equal the project's (renamed); `--write` records it as the verified baseline. Exit code `1` when nothing matches. |
| `upgrade --check [--to X.Y.Z] [--from X.Y.Z]` | CHANGELOG entries and upgrade notes since the recorded version, plus any `unverified`/`partial` hint. |
| `upgrade --plan [--to X.Y.Z] [--from X.Y.Z]` | Changed files by tier, with the local (renamed) path of each. `--from` plans from an older release (recovery). |
| `upgrade --apply [--to X.Y.Z] [--from X.Y.Z] [--branch NAME] [--managed-only]` | Merge on a new branch as described in section 3; exit code `1` when conflicts remain. Refuses an unverified baseline unless `--from` names one. |
| `fleet [--markdown\|--json] [--discover] [--fail-on-drift]` | Every sibling of `tools/siblings.json`: app release, lineage, status vs latest, CI health, open PRs, branch protection, Pages. `--discover` lists public repos of the owner that record this boilerplate but are not registered. |
| `registry --check\|--write` | Render the README showcase and `04. Documentation/PROJECTS.md` from `tools/siblings.json`. |
| `related --repo OWNER/NAME --dir PATH --check\|--write` | Render the closing `Related repos` section of that sibling's `README.md` (boilerplate plus the other siblings) between `<!-- related-repos:start -->` and `<!-- related-repos:end -->`; line endings of the working copy are kept. |

---

## 6. Project Registry & Fleet Check

- `tools/siblings.json` is the single source of the registry (privacy rule: public repositories only, private ones only with the owner's opt-in). Relations are `derived` (bootstrap lineage) and `adopted` (pre-boilerplate or structure-only reference).
- Each sibling names its own CI workflow in `ci_workflow` (default `CI`). `fleet` reads the CI health of the default branch from **that workflow on that commit only** — Pages, CodeQL or dependency-graph runs never count:
  - `verified`: it succeeded on the head commit, or — when release on merge made the head with `GITHUB_TOKEN`, which starts no workflow — on the head commit of the pull request the head merged;
  - `failed`: it failed or was cancelled there;
  - `pending`: queued or running;
  - `unknown`: it never ran on either commit, or GitHub could not be read.
- A sibling whose repository or `project-status.json` cannot be read is `unavailable`, never clean.
- `.github/workflows/fleet-check.yml` runs `fleet --markdown --fail-on-drift` every Monday and on demand, in this repository only, and writes the table to the run summary. A red run means a **derived** sibling lags behind the latest release, records no lineage, has an `unverified` baseline or `partial` upgrade; any sibling is `unavailable` or has CI `failed`/`unknown`; or a sibling's `Related repos` section is `missing` or `stale`.
- Every registered sibling ends its README with a `Related repos` section (`related --repo OWNER/NAME --dir <checkout> --write`) so that each project points back to the boilerplate and to the other siblings. The block is generated, never hand-edited.

---

## 7. Upstream Learning Loop

A fix or improvement found in a sibling that benefits every sibling goes **upstream first** (skill `boilerplate-contribute`): generalize it, open a `learn/<topic>` PR here (or a `Boilerplate Learning Proposal` issue), release it with upgrade notes, then roll it out with `upgrade --apply` in each sibling (skill `boilerplate-upgrade`).

## 8. Fixes in Project-Owned Files

Some fleet-wide fixes live in files the upgrade never touches (`site/**`), so each sibling ports them by hand from the upgrade notes, and `01. Planning/PROJECT-REVIEW.md` tracks where each one applies. The scoped service worker (B01) is the main case. Every GitHub Pages site of one owner shares one origin (`<owner>.github.io`), and the Cache Storage of an origin is shared too. So a service worker that deletes "every cache except mine" on activation wipes the offline copy of every other app of that owner. When porting it:

1. Name caches after both the app and its scope (`<slug>:<scope path>:v<N>`).
2. Delete only caches with that prefix, plus the app's own pre-scoping name.
3. Read with `caches.open(CACHE).then((c) => c.match(request))`, not the global `caches.match`.
4. Wrap runtime `cache.put` in `event.waitUntil` (with a `.catch`, so a failed write never fails the fetch), and cache only same-scope `200` responses: `cache.put` rejects partial `206` responses.

Installed copies download the shell once more on their next visit; nothing else migrates.
