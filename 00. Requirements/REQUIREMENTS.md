# Requirements

## Product brief

This template provides a production-ready starting point for cross-device (**Mobile, Tablet, and Desktop 3-Pane**) Python + zero-build web applications and optional **MiniMax `mmx 1.0.31+`** multimodal studios. A new project instantiated via `tools/bootstrap.py` should replace this brief with its own purpose, target user, smallest useful workflow, and explicit non-goals while keeping the starter requirements that still apply.

| ID | Requirement | Acceptance |
| :--- | :--- | :--- |
| **APP-001** | Render cleanly across Mobile (`360–767px`), Tablet (`768–1023px`), and Desktop 3-Pane (`>= 1024px / 1200px+`). | Playwright E2E and `tools/qa_capture.py` confirm **0px horizontal overflow**, **>= 44×44 px tap targets**, safe-area mobile bottom dock, and zero console/page errors across all tested viewports. |
| **APP-002** | Provide zero-FOUC theming, keyboard shortcuts, accessibility, and Chrome Reading Mode metadata. | Inline theme boot prevents flash of unstyled content across all three themes (`midnight-gold`, `daylight-slate`, `tokyo-night`); `theme-color` and `color-scheme` stay synced; `1`/`2`/`3`, `T`, `[`, `?`, and `Esc` work; `prefers-reduced-motion` and `@media print` are honored. |
| **APP-003** | Bundle `site/` into a single autonomous offline HTML file with zero external CDNs. | `python -m webapp_starter.cli build` outputs `dist/<slug>-standalone.html`; `bundler.find_external_dependencies()` returns `[]` and Playwright confirms zero external HTTP(S) requests. |
| **APP-004** | Serve local development builds strictly on loopback (`127.0.0.1`). | `python -m webapp_starter.cli serve` binds only to `127.0.0.1` with `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. |
| **APP-005** | Make a deployed copy installable as an app and usable offline. | `site/manifest.webmanifest` (`display: standalone`, relative `start_url`/`scope`), `site/sw.js` precaching the shell, and `site/icons/` pass the manifest/service-worker checks and the Playwright installability + offline reload test; the standalone bundle contains no manifest or service worker. |
| **TPL-001** | Bootstrap a new standalone app in one command with optional `--without-mmx`. | `python tools/bootstrap.py --name ... --slug ... [--without-mmx] --render-banner` renames `src/<pkg>`, updates metadata and branding, resets `project-status.json` to stage `00`, clears project bug entries, and passes `security_audit.py`. |
| **TPL-002** | Keep repository governance, `00–05` lifecycle docs, and agent skills synchronized across harnesses. | `tests/test_project_hygiene.py` enforces root allowlist tidiness, `project-status.json` schema, UTF-8/zero-NUL markdown, version parity, and byte-identical `.agents/skills/` ↔ `.github/skills/`. |
| **TPL-003** | Enforce portable paths and zero secret leakage across machines and cloud sessions. | `src/webapp_starter/paths.py` discovers repo root dynamically via `pyproject.toml`; `tools/security_audit.py` reports 0 secrets, private keys, or hardcoded personal profile paths. |
| **TPL-004** | Ship a reusable bug log and verification matrix with every generated project. | `03. Testing/BUG_REPORT.md` and `03. Testing/TESTING.md` travel with the template; `tools/bootstrap.py` preserves instructions and resets the project log to empty. |
| **TPL-006** | Let derived projects track, inspect and apply boilerplate updates, and keep a public sibling registry. | `project-status.json` records `boilerplate` lineage at bootstrap; `tools/boilerplate_upgrade.py` reports `version`, lists upgrade notes, plans and applies manifest-classified 3-way merges into the renamed package on a branch, and renders the README/PROJECTS registry from `tools/siblings.json`. |
| **TPL-005** | Provide non-destructive global harness standards sync. | `tools/install_harness_rules.py` installs, checks, and uninstalls delimited rules blocks across Antigravity/Gemini, Claude Code, Codex, OpenCode, and Kilo Code without overwriting user notes. |
| **MOD-001** | Keep MiniMax `mmx 1.0.31+` strictly optional and policy-enforced when adopted. | `cli doctor` exits `0` without `mmx` (unless `--require-mmx`); when used, `src/webapp_starter/mmx.py` pins `MiniMax-M4`, `MiniMax-H3-Image`, `MiniMax-H3`, `speech-2.8-hd` (+ direct `t2a_v2` HTTPS), `asr-1.0`, `MiniMax-VLM`, and `music-3.0` (blocking `<= music-2.6`). |

## Product decisions for a new app

- Define the primary user workflow, target devices (phone, tablet, desktop), offline requirements, and data persistence boundaries.
- Decide explicitly whether optional MiniMax multimodal AI (`MOD-001`) is enabled or disabled (`--without-mmx`).
- Record any API/storage boundaries, secret handling rules (never committed to Git), and degraded/offline UX behavior before moving to [`01. Planning/PLAN.md`](../01.%20Planning/PLAN.md).
