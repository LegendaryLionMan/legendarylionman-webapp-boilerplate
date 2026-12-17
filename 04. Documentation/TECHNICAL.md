# Technical Architecture — WebApp Boilerplate

This document describes the modular architecture, responsive layout system, optional MiniMax `mmx 1.0.31+` integration, offline HTML bundler, and automated verification pipeline.

---

## 1. High-Level System Architecture

```mermaid
flowchart LR
    CLI["src/webapp_starter/cli.py\nstatus · doctor · models · build · serve"] --> Paths["paths.py\nPortable Root Discovery"]
    CLI --> Bundler["bundler.py\nZero-CDN Standalone HTML"]
    CLI -. "optional" .-> MMX["mmx.py\nMiniMax mmx 1.0.31+"]
    Site["site/\nindex.html · styles.css · app.js"] --> Bundler
    Bundler --> Dist["dist/webapp-starter-standalone.html"]
    Tools["tools/\nbootstrap · render_branding\nqa_capture · security_audit\ninstall_harness_rules"] --> QA["04. Documentation/header-banner.png\nqa_screenshots/*.png"]
```

**Written equivalent:**
1. `src/webapp_starter/cli.py` reads repository paths from `paths.py`, optionally delegates AI commands to `mmx.py`, and bundles `site/` via `bundler.py` into `dist/<slug>-standalone.html`.
2. `tools/` manages project bootstrap, header banner and icon rendering, Playwright QA screenshots, documentation checks, security gates, and global harness sync.

---

## 2. Python Core Modules (`src/webapp_starter/`)

- **`paths.py`**: Walks upward from `Path(__file__).resolve()` until `pyproject.toml` is found (`_find_project_root()`), resolving `REPO_ROOT`, `SITE_DIR`, `DIST_DIR`, `DOCS_DIR` (`04. Documentation/`), `LIFECYCLE_DIRS` (`00`–`05`), `PROJECT_STATUS_PATH` (`project-status.json`), `TOOLS_DIR`, and `QA_SCREENSHOTS_DIR` with `WEBAPP_STARTER_*` env overrides and `default_temp_dir()` via `tempfile.gettempdir()`.
- **`bundler.py`**: Compiles `site/index.html` into a single offline-capable HTML file in `dist/` by inlining local `<link rel="stylesheet">`, `<script src="...">`, and `<img>` assets as data URIs, then asserting zero external `http(s)://` stylesheet/script/font references (`strict_offline=True`). It first strips the `PWA-BEGIN`/`PWA-END` blocks (manifest, icons, service worker registration) that a single local file cannot use.
- **`cli.py`**:
  - `status [--stage 00..05] [--focus "..."]`: Reads or updates `project-status.json` for `00`–`05` stage tracking and agent handoffs.
  - `doctor [--require-mmx]`: Validates Python runtime, portable paths, `project-status.json`, `site/index.html`, PWA files (`pwa_ready`), and optional `mmx` status. Returns `0` when `site/` is healthy even if `mmx` is absent, unless `--require-mmx` is supplied.
  - `models`: Prints pinned MiniMax model IDs as JSON.
  - `build [--site-dir] [--out]`: Generates the standalone offline HTML bundle.
  - `serve [--port 8765] [--dir site]`: Starts a local `ThreadingHTTPServer` bound strictly to `127.0.0.1` with `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, and `.webmanifest` served as `application/manifest+json`.
- **`mmx.py` *(Optional)***:
  - Pinned models (`LATEST_MODELS`): `MiniMax-M4` (`MiniMax-M3.1-Flash` fast), `MiniMax-H3-Image` (`image-01` fallback), `MiniMax-H3` (`MiniMax-Hailuo-2.3` legacy), `speech-2.8-hd` (`speech-2.8-turbo`), `asr-1.0`, `MiniMax-VLM`, and `music-3.0` (`validate_music_model()` blocks `music-2.6` and older).
  - Cross-platform binary resolution (`resolve_mmx_cmd()`), `rc=6` transport retry (`_run_with_retry()`), Windows CLI safeguards (never `--quiet` + `--output json` on `text chat`; `%TEMP%` `--messages-file`; `--aspect-ratio` & `--out`; direct `t2a_v2` HTTPS helper `speech_synthesize_direct()` avoiding Windows audio truncation), ms quota normalization (`parse_quota_payload()`), and masked key previews (`_mask_key()`).

---

## 3. Zero-Build Cross-Device Frontend (`site/`)

- **Zero build step & zero external CDNs**: Plain HTML5, CSS custom properties, and strict-mode vanilla JS.
- **Responsive layout progression**:
  - `< 768px` (**Mobile**): Single-column canvas + fixed safe-area bottom dock (`env(safe-area-inset-bottom)`), `>= 44×44 px` touch targets.
  - `768–1023px` (**Tablet Portrait**): Top navigation tabs, adaptive 2-column hero metrics, slide-over right inspector drawer.
  - `1024–1199px` (**Tablet Landscape / Small Desktop**): Collapsible `240px` left rail (`[`), 2-column workspace cards, drawer inspector.
  - `>= 1200px` (**Wide Desktop 3-Pane**): Left rail (`240px`) + fluid workspace canvas + sticky docked right inspector (`296px`).
- **Theming & A11y**: 3 curated `:root[data-theme="..."]` themes (`midnight-gold`, `daylight-slate`, `tokyo-night`) with zero-FOUC inline boot, dynamic `<meta name="theme-color">`, `color-scheme`, `supported-color-schemes`, `prefers-reduced-motion`, `prefers-contrast: more`, skip link, ARIA landmarks/states, keyboard shortcuts (`1`/`2`/`3`, `T`, `[`, `?`, `Esc`), and `@media print`.
- **Installable PWA**: `manifest.webmanifest` (`display: standalone`, relative `start_url`/`scope` so sub-path hosting works), `sw.js` (precached shell, cache-first images, network-first with cache fallback), and `icons/` (`192`/`512` `purpose: any`, `512` `purpose: maskable`, `apple-touch-icon.png`, rendered by `tools/render_icons.py`). All PWA references in `index.html` live inside `PWA-BEGIN`/`PWA-END` blocks so `bundler.py` can drop them.
- **Optional MiniMax Gate**: `html[data-mmx-enabled="false"]` hides `.mmx-feature` UI blocks cleanly when instantiated with `python tools/bootstrap.py --without-mmx`.

---

## 4. Verification & CI Architecture

| Check | Command | What It Enforces |
| :--- | :--- | :--- |
| **Unit & Hygiene Tests** | `python -m pytest tests/ -q -m "not browser"` | `mmx.py` flags/models, `bundler.py`, `cli.py`, `bootstrap.py`, `install_harness_rules.py`, data safety (`test_data_safety.py`: bootstrap preflight/rollback/escaping, status-file validation, byte-exact harness-rule round trips, redacted audit output), repo-root tidiness allowlist, UTF-8/NUL-byte check, version parity, `.agents/skills/` ↔ `.github/skills/` byte parity |
| **Playwright E2E Suite** | `python -m pytest tests/ -q -m browser` | Live `site/` + standalone `dist/` bundle across `360×800`, `390×844`, `768×1024`, `1024×768`, `1280×800`, `1440×900` (0 console errors, 0px overflow, `>= 44px` tap targets, zero external network requests in bundle) |
| **Accessibility Suite** | `python -m pytest tests/test_e2e_browser.py -q -m browser -k "dialog or drawer or tabs_move or every_width or prompt_preview"` | Native help dialog (no background shortcuts, Tab wrap both ways, focus restore incl. removed opener, tap-outside, keyboard reopen); inspector drawer inert when closed, modal when open, reconciled across 1200px both ways; roving-tabindex tabs (AI and non-AI); text contrast ≥ 4.5:1, ≥ 44px targets and 0px overflow at 360/390/767/768/899/900/1023/1024/1199/1200/1280/1440 in every theme and view, plus drawer/dialog open; print hides app chrome; saved `prompt.txt` byte-exact |
| **PWA Installability** | `python -m pytest tests/test_e2e_browser.py -q -m browser` | Manifest link, service worker activation, precached shell, and offline reload of `site/` |
| **Deterministic QA Shots** | `python tools/qa_capture.py` | Regenerates all 6 screenshots in `qa_screenshots/` with layout hygiene assertions |
| **Secret & Path Audit** | `python tools/security_audit.py` | 0 API keys, private keys, credentialed URIs, or hardcoded user profile paths; findings show rule + file:line, never the matched text |
| **Lineage &amp; Upgrade Engine** | `python -m pytest tests/test_boilerplate_upgrade.py -q` | Lineage parsing (standard, list, Portuguese keys), manifest coverage of every tracked file, registry ↔ README/PROJECTS sync, the `Related repos` block of a sibling README, and end-to-end `upgrade --check/--plan/--apply` against throwaway Git repos (renamed package, clashing project tags, conflicts, `--managed-only` → pending → full apply → empty plan, `--from` recovery), `verify` against tag and post-tag commits, bootstrap provenance (clone, template copy, archive), and fleet CI/availability states |
| **GitHub Actions CI** | `.github/workflows/ci.yml` | `verify` matrix (Ubuntu py3.11 + py3.13, Windows py3.13) with dev extras: CLI, lineage/registry check, unit/hygiene tests, `security_audit.py`; separate `browser` job runs the Playwright E2E + PWA installability suite (AI and non-AI pages); `generated app` jobs bootstrap *Harbor studio* (py3.13) and *Harbor plain* `--without-mmx` (py3.11) into a fresh Git index and run their full suite, CLI, audit and `qa_capture.py` |
| **Release &amp; Fleet Workflows** | `.github/workflows/release.yml`, `fleet-check.yml` | Release on merge dispatches `release.yml` on the new tag (the owner may run it by hand with an existing tag): it checks the tag against every version field (`auto_release.py check-tag`), runs `pytest -m "not browser"` at that commit, builds `dist/*-standalone.html` and lets only the upload job write, after confirming the tag did not move; no push-tag or published-release trigger; weekly fleet check fails when a derived sibling lags behind the latest release or has an unverified/partial lineage, a sibling is unavailable or its own CI workflow failed or never ran on the default branch head, or a sibling's `Related repos` section is missing or stale |

---

## 5. Boilerplate Lineage, Upgrades &amp; Siblings (`tools/boilerplate_upgrade.py`)

- **Lineage**: `project-status.json` → `boilerplate {repo, version, revision, synced_at}` (written by `bootstrap.py`; `adopt` records it for older projects). The reader also accepts lists and Portuguese keys.
- **Manifest**: `tools/boilerplate-manifest.json` sorts every tracked file into `managed`, `merge` or `project_owned`; `upstream_reference` files are never renamed.
- **Upgrade**: upstream tags are fetched into `refs/boilerplate/tags/*` (no clash with the project's own tags); each changed file is renamed like bootstrap did (`src/webapp_starter/` → `src/<package>/`, identifiers) and merged with `git merge-file` on `chore/boilerplate-upgrade-vX.Y.Z`.
- **Registry &amp; fleet**: `tools/siblings.json` renders the README showcase and `PROJECTS.md` (`registry --write`); `fleet` queries each sibling's lineage, release, CI health (its `ci_workflow` on the default branch head: `verified`/`failed`/`pending`/`unknown`), open PRs, branch protection, Pages and `Related repos` section through `gh`. `related --repo OWNER/NAME --dir <checkout> --write` renders the closing `Related repos` section of a sibling README (boilerplate plus the other siblings, CRLF-safe).

Full contract: [`BOILERPLATE-UPGRADES.md`](BOILERPLATE-UPGRADES.md).
