# AI Agent Quick-Start & Invariants — WebApp Boilerplate

Apply documentation exclusions relative to the project root. Test the checker on a generated project inside `.tmp`.

This repository is a **harness- and LLM-agnostic** template for cross-device (**Mobile + Tablet + Desktop 3-Pane**) Python + zero-build web applications and optional **MiniMax `mmx 1.0.31+`** multimodal studios.

All AI coding agents — Gemini/Antigravity, Claude Code, Codex, VS Code GitHub Copilot, Kilo Code, OpenCode, Hermes, MiniMax, and others — MUST treat this file and [`04. Documentation/STRUCTURE-POLICY.md`](04.%20Documentation/STRUCTURE-POLICY.md) as the single canonical source of truth.

Start each session by running `python -m webapp_starter.cli status` and reading [`project-status.json`](project-status.json), [`00. Requirements/REQUIREMENTS.md`](00.%20Requirements/REQUIREMENTS.md), and the active stage document (plus [`03. Testing/BUG_REPORT.md`](03.%20Testing/BUG_REPORT.md) during debug sessions).

---

## 1. Non-Negotiable Invariants

1. **Cross-Device Responsive UX (Mobile + Tablet + Desktop 3-Pane)**:
   - Support **Mobile (`360–767px`)** (bottom dock + `env(safe-area-inset-*)`), **Tablet (`768–1023px`)**, and **Desktop 3-Pane (`>= 1024px / 1200px+`)** (collapsible left rail + fluid canvas + docked right inspector).
   - Enforce **0px horizontal overflow**, **≥ 44×44 px tap targets** on all primary interactive buttons, zero-FOUC `:root[data-theme="..."]` themes, keyboard navigation (`1`/`2`/`3`, `T`, `[`, `?`, `Esc`), Chrome Reading Mode meta tags (`theme-color`, `color-scheme`, `supported-color-schemes`), `prefers-reduced-motion`, `prefers-contrast: more`, and `@media print`.
2. **Zero-Build & Autonomous Offline HTML Contract**:
   - `site/` uses plain HTML, CSS custom properties, and vanilla JS with **zero external CDNs or webfont `@import` calls**.
   - `python -m webapp_starter.cli build` compiles `site/` into a single autonomous offline HTML file in `dist/` with 0 external HTTP(S) resource requests.
   - Local dev servers (`cli serve`) MUST bind strictly to `127.0.0.1` (never `0.0.0.0`).
   - `site/` ships `manifest.webmanifest`, `sw.js`, and `icons/` so a deployed copy is installable as an app and opens offline; the standalone bundle MUST stay free of them (the bundler strips the `PWA-BEGIN`/`PWA-END` blocks).
3. **Optional MiniMax `mmx 1.0.31+` Policy**:
   - MiniMax is **strictly optional** per project: non-AI apps must run, test (`pytest`), bundle (`cli build`), and pass `cli doctor` with exit code `0` even when `mmx` is not installed (pass `--require-mmx` when an AI app requires it).
   - Whenever MiniMax IS used, route ALL calls through [`src/webapp_starter/mmx.py`](src/webapp_starter/mmx.py):
     - Pinned models: `MiniMax-M4` (`MiniMax-M3.1-Flash` fast), `MiniMax-H3-Image`, `MiniMax-H3`, `speech-2.8-hd` (+ direct `t2a_v2` HTTPS on Windows), `asr-1.0`, `MiniMax-VLM`, `music-3.0` (blocking `music-2.6` and older).
     - NEVER combine `--quiet` with `--output json` on `mmx text chat`; use bare Windows `%TEMP%` paths with `--messages-file` for long prompts; use `--aspect-ratio` and `--out` on `image generate`; treat `mmx quota show` timestamps as milliseconds.
4. **Portable Paths & Zero Secret Leakage**:
   - Resolve all paths via [`src/webapp_starter/paths.py`](src/webapp_starter/paths.py) (`_find_project_root()`, `Path.home()`, `tempfile.gettempdir()`).
   - Never hardcode personal user paths (`C:\Users\<user>\...`, `/Users/<user>/...`, `/home/<user>/...`) or commit API keys, tokens, `.env*`, or private keys.

---

## 2. Multi-Agent Workspace Tidiness & Handoff Protocol

Because multiple harnesses and LLMs work on this codebase over time, **strict tidiness is mandatory** (enforced by `tests/test_project_hygiene.py` and [`04. Documentation/STRUCTURE-POLICY.md`](04.%20Documentation/STRUCTURE-POLICY.md)):

| Directory / Path | Exclusive Purpose |
| :--- | :--- |
| `project-status.json` | Active lifecycle stage (`00`–`05`) &amp; current focus manifest |
| `00. Requirements/` | Product brief, stable requirement IDs &amp; acceptance criteria (`REQUIREMENTS.md`) |
| `01. Planning/` | Milestones, architecture decisions (`PLAN.md`) &amp; backlog experiments (`IDEAS.md`) |
| `02. Implementation/` | Implementation map (`README.md`) &amp; core/optional modules (`MODULES.md`) |
| `03. Testing/` | Verification matrix/evidence (`TESTING.md`) &amp; reusable debug log (`BUG_REPORT.md`) |
| `04. Documentation/` | `TECHNICAL.md`, `USER_MANUAL.md`, `WRITING-GUIDE.md`, `VISUAL-GUIDE.md`, `GLOSSARY.md`, `STRUCTURE-POLICY.md`, `HARNESS-RULES.md`, `SKILLS.md`, `header-banner.png` |
| `05. Go-Live/` | SemVer release, verification &amp; publishing checklist (`RELEASE.md`) |
| `src/webapp_starter/` | Production Python modules (`paths.py`, `bundler.py`, `cli.py`, optional `mmx.py`) |
| `site/` | Zero-build frontend (`index.html`, `styles.css`, `app.js`, `manifest.webmanifest`, `sw.js`, `icons/`, optional local assets) |
| `tools/` | Repo automation (`bootstrap.py`, `render_branding.py`, `render_icons.py`, `branding.json`, `qa_capture.py`, `check_documentation.py`, `security_audit.py`, `install_harness_rules.py`) plus boilerplate lineage &amp; siblings (`boilerplate_upgrade.py`, `boilerplate-manifest.json`, `siblings.json`) |
| `tests/` | Automated `pytest` unit, hygiene &amp; Playwright multi-viewport E2E tests |
| `qa_screenshots/` | Deterministic Playwright captures referenced in `README.md` |
| `dist/` *(gitignored)* | Generated standalone offline HTML builds |
| OS `%TEMP%` / `.tmp/` *(gitignored)* | Ephemeral scratch scripts, debug dumps, or temporary logs |

### Hard Tidiness Rules for Every Agent Session
- **NEVER drop scratch files at repo root**: No `REPORT-*.md`, duplicate `PLAN-*.md`, `temp_*.py`, `debug_*.html`, `*.log`, `*.bak`, or ad-hoc `*.png` files in the root folder. `tests/test_project_hygiene.py` fails CI on any unlisted root file.
- **One canonical source of truth**: Update existing docs in place instead of creating `*-v2.md` / `*-NOTES.md` duplicates.
- **Clean handoff before stopping**: Delete temporary scratch files, verify `git status` contains only intentional tracked changes, and ensure `pytest` + `security_audit.py` pass before handing off to another agent or human.
- **Keep skills synced**: `.agents/skills/` and `.github/skills/` MUST stay byte-for-byte identical (checked automatically by `tests/test_project_hygiene.py`).
- **Clear docs & accessible visuals (`TPL-007–009`)**: Follow [`04. Documentation/WRITING-GUIDE.md`](04.%20Documentation/WRITING-GUIDE.md), [`VISUAL-GUIDE.md`](04.%20Documentation/VISUAL-GUIDE.md), and [`GLOSSARY.md`](04.%20Documentation/GLOSSARY.md). Put warnings before irreversible actions, separate read-only vs. generator vs. loopback vs. remote commands, pair every diagram/image with text equivalents, and run `python tools/check_documentation.py` (blocking) plus `--advisory` (review tips) when editing docs or UI.

---

## 3. Mandatory Verification Loop

Run before every commit or handoff:

```powershell
python -m webapp_starter.cli status
python -m webapp_starter.cli doctor --strict
python -m webapp_starter.cli build
python tools/check_documentation.py
python -m pytest tests/ -q
python tools/qa_capture.py
python tools/security_audit.py
python tools/security_gate.py --profile webapp --offline --fail-on high
python tools/deps_check.py --profile webapp --offline --markdown
python tools/boilerplate_upgrade.py registry --check
```

Visually inspect regenerated `04. Documentation/header-banner.png` and `qa_screenshots/*.png` whenever branding or UI changes.

### Automatic Documentation & Release Gates
- **Automatic Doc-Sync Gate**: Whenever code, CLI flags, UI layout, MiniMax policies, or tools change, update `README.md`, `AGENTS.md`, `04. Documentation/TECHNICAL.md`, `04. Documentation/USER_MANUAL.md`, `CHANGELOG.md`, and matching skills in **both** `.agents/skills/` and `.github/skills/` in the same commit cycle.
- **Release-on-Merge Rule**: Every pull request merged into the default branch publishes a release: fewer than 5 pull requests in the release → patch (`v1.4.2` → `v1.4.3`), 5 or more → minor (`v1.4.3` → `v1.5.0`); the major number changes only with the owner's approval (Actions → *Release on merge* → Run workflow → `bump: major`). `.github/workflows/auto-release.yml` + `tools/auto_release.py` (managed, identical in every repository) do it after each merge, driven by the project's `tools/release.json`: they count the pull requests since the last tag, bump every configured version field, move `CHANGELOG.md` `[Unreleased]` into the dated section with a **Pull requests** list, run the project's `after_bump` commands, open the `release/vX.Y.Z` pull request, wait for its required checks, merge it, tag the merge commit and start the `publish` workflows. CI's step *Versions are bumped only by the release workflow* (`auto_release.py guard`) fails any other pull request that changes the version, so the rule holds for every harness, LLM and person. Repository needs: default branch protected with required checks, and Actions → General → *Allow GitHub Actions to create and approve pull requests* on. The release pull request is opened with the repository secret `RELEASE_TOKEN` (the owner's fine-grained personal access token: Contents, Pull requests and Workflows read and write), so its checks run like those of any pull request; without it GitHub holds them on every release until the owner clicks *Approve and run workflows*. Setting up a new repository (branch protection, `RELEASE_TOKEN`) is the owner's job: point them to `05. Go-Live/RELEASE.md` § 0 and never ask for, accept or store the token. In a pull request never edit version numbers, push tags or run `gh release create`; write the change (and any `### Upgrade notes for derived projects`) under `## [Unreleased]`. Checklist: [`05. Go-Live/RELEASE.md`](05.%20Go-Live/RELEASE.md).

---

## 4. Included Agent Skills (`.agents/skills/` &amp; `.github/skills/`)

Read the matching skill before modifying its subsystem:
- [`webapp-bootstrap`](.agents/skills/webapp-bootstrap/SKILL.md)
- [`webapp-mmx-multimodal`](.agents/skills/webapp-mmx-multimodal/SKILL.md)
- [`webapp-mobile-tablet-ux`](.agents/skills/webapp-mobile-tablet-ux/SKILL.md)
- [`webapp-qa-validation`](.agents/skills/webapp-qa-validation/SKILL.md)
- [`security-and-deps`](.agents/skills/security-and-deps/SKILL.md)
- [`maintain-project-docs`](.agents/skills/maintain-project-docs/SKILL.md)
- [`boilerplate-upgrade`](.agents/skills/boilerplate-upgrade/SKILL.md)
- [`boilerplate-contribute`](.agents/skills/boilerplate-contribute/SKILL.md)

---

## 5. Boilerplate Lineage &amp; Sibling Projects

- Derived projects record the boilerplate release they came from in the `boilerplate` block of `project-status.json` (written by `tools/bootstrap.py`). Check and apply upstream changes with `python tools/boilerplate_upgrade.py version` / `upgrade --check` / `--plan` / `--apply` (contract: [`04. Documentation/BOILERPLATE-UPGRADES.md`](04.%20Documentation/BOILERPLATE-UPGRADES.md), shared with the M5Stack StopWatch Boilerplate).
- A bug or enhancement common to all siblings is fixed **here first**, released with a `### Upgrade notes for derived projects` CHANGELOG subsection, then rolled out per sibling (skills `boilerplate-contribute` → `boilerplate-upgrade`).
- The public sibling registry is [`tools/siblings.json`](tools/siblings.json); after editing it run `python tools/boilerplate_upgrade.py registry --write` (renders the README showcase and [`04. Documentation/PROJECTS.md`](04.%20Documentation/PROJECTS.md)). Never list private repositories without the owner's opt-in. `fleet --markdown` shows every sibling's live lineage, release and CI health; each entry names its CI workflow in `ci_workflow`. Each sibling README ends with a `Related repos` block between `<!-- related-repos:start -->` and `<!-- related-repos:end -->`, rendered with `python tools/boilerplate_upgrade.py related --repo OWNER/NAME --dir <checkout> --write`; `fleet` reports `missing` or `stale` blocks.
