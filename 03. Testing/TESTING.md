# Testing and evidence

Run all verification commands from the repository root. Record observed evidence with the date, tested revision, environment, command, and result.

Track defects, investigations, and debug-session handoffs in [`BUG_REPORT.md`](BUG_REPORT.md).

## Requirement-to-Check Matrix

| Requirement | Check | Command or observation |
| :--- | :--- | :--- |
| **APP-001** | Cross-device layout, 0px overflow & `>= 44×44 px` tap targets | `python -m pytest tests/test_e2e_browser.py -q` and `python tools/qa_capture.py` (visually inspect `qa_screenshots/*.png`) |
| **APP-002** | Zero-FOUC themes, shortcuts, ARIA & print styles | Covered by `tests/test_e2e_browser.py` (`midnight-gold`, `daylight-slate`, `tokyo-night`, keyboard & drawer controls) |
| **APP-003** | Zero-CDN standalone offline HTML bundle | `python -m webapp_starter.cli build` and `tests/test_cli_and_bundler.py` + `tests/test_e2e_browser.py` |
| **APP-004** | Loopback-only local server (`127.0.0.1`) | `python -m webapp_starter.cli serve --port 8765` (binds strictly to `127.0.0.1`) |
| **APP-005** | Installable PWA: manifest, icons, service worker & offline shell | `python -m pytest tests/test_cli_and_bundler.py tests/test_e2e_browser.py -q` and `python tools/render_icons.py` |
| **TPL-001** | One-command project bootstrap (`--dry-run` & `--without-mmx`) | `python -m pytest tests/test_bootstrap.py -q` |
| **TPL-002** | Root tidiness, `00–05` governance, UTF-8, version & skill parity | `python -m pytest tests/test_project_hygiene.py -q` |
| **TPL-003** | Portable paths & zero secret/personal-path leakage | `python tools/security_audit.py` |
| **TPL-004** | Reusable bug log & clean bootstrap reset | `tests/test_bootstrap.py` verifies `BUG_REPORT.md` resets cleanly below `<!-- project-bug-log -->` |
| **TPL-005** | Non-destructive global harness rules sync | `python tools/install_harness_rules.py --check` and `tests/test_bootstrap.py` |
| **TPL-006** | Boilerplate lineage, upgrades & sibling registry | `python -m pytest tests/test_boilerplate_upgrade.py -q` and `python tools/boilerplate_upgrade.py registry --check` |
| **TPL-009** | Documentation checks in generated projects | `python -m pytest tests/test_documentation.py -q` covers broken links, diagrams, offline HTML and advisory prose inside a parent `.tmp` directory. |
| **MOD-001** | Optional MiniMax `mmx 1.0.31+` client & policy guards | `python -m pytest tests/test_mmx.py -q` and `python -m webapp_starter.cli doctor` |

## Standard Verification Loop

```powershell
python -m webapp_starter.cli status
python -m webapp_starter.cli doctor
python -m webapp_starter.cli build
python -m pytest tests/ -q
python tools/qa_capture.py
python tools/security_audit.py
```

<!-- project-evidence-log -->

## Project evidence

| Date | Scope | Result |
| :--- | :--- | :--- |
| 2026-12-09 | Initial `v1.0.0` template baseline (`7d0d175`) | Unit, hygiene, bootstrap, MiniMax policy, and Playwright E2E tests passed; 6 multi-viewport screenshots captured; `security_audit.py` passed with 0 findings. |
| 2026-12-09 | `v1.0.1` hybrid `00`–`05` lifecycle + CI `@v7` release | `cli status`, `cli doctor`, `cli build` (57.6 KB), `pytest` (32 passed), `render_branding.py`, `qa_capture.py` (6 shots), and `security_audit.py` (0 findings) all passed. |
| 2026-12-09 | PWA installability (`feat/pwa-installability`) | `cli doctor` (`pwa_ready: true`), `cli build` (57.6 KB, no manifest or service worker), `pytest` (36 passed, incl. Playwright installability + offline reload), `render_icons.py` (4 icons), and `security_audit.py` (0 findings). |
