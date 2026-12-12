---
name: webapp-qa-validation
description: >-
  Run the full verification loop including pytest unit, hygiene & Playwright E2E
  tests, multi-viewport qa_capture.py screenshots, security_audit.py secret/path
  scans, visual image inspection, and live interactive browser checks across
  Mobile, Tablet, and Desktop. Use before finishing any feature, UI, or tool change.
---

# QA, Security & Live Browser Validation Guide

Execute this full verification loop before committing, handing off to another agent, or shipping a release:

## 1. Automated Verification Suite

```powershell
python -m webapp_starter.cli status
python -m webapp_starter.cli doctor --strict
python -m webapp_starter.cli build
python -m pytest tests/ -q
python tools/qa_capture.py
python tools/security_audit.py
```

All commands MUST exit `0`:
- **`pytest`**: Passes unit tests (`mmx`, `cli`, `bundler`, `bootstrap`, `install_harness_rules`), hygiene tests (root tidiness allowlist, UTF-8/no-NUL bytes, version parity, `.agents/skills/` ↔ `.github/skills/` parity, security scan), and `@pytest.mark.browser` Playwright E2E tests.
- **`tools/qa_capture.py`**: Regenerates all 6 deterministic screenshots in `qa_screenshots/` asserting **0 console errors**, **0 page errors**, **0px horizontal overflow**, and **`>= 44×44 px` tap targets**. In apps bootstrapped `--without-mmx` it skips the MiniMax views (shot 6 shows Offline instead of Models). It waits for theme toasts to clear before each shot.
- **Both MiniMax modes**: `tests/test_e2e_browser.py` runs every layout case against the page with `data-mmx-enabled="true"` and `"false"`. In non-AI mode, no `.mmx-feature` element may render or receive focus from real Tab presses. CI's `generated app` jobs repeat the full suite inside freshly bootstrapped projects.
- **`tools/security_audit.py`**: Reports **0** API keys, tokens, private keys, credentialed DB URIs, or hardcoded personal profile paths.

## 2. Multi-Viewport Visual Inspection (Mandatory)

After generating or modifying `04. Documentation/header-banner.png` or `qa_screenshots/*.png`, inspect every PNG visually at 1:1 scale for:
- Text clipping, truncation, or overlapping pills/buttons
- Crisp contrast in both dark (`midnight-gold`, `tokyo-night`) and light (`daylight-slate`) themes
- Clean mobile bottom dock alignment (`390×844`), tablet portrait/landscape balance (`768×1024`, `1024×768`), and desktop 3-pane proportions (`1440×900`, `1280×800`)

## 3. Live Interactive Browser Validation

When UI behavior changes, launch the local server (`python -m webapp_starter.cli serve --port 8765`) and verify interactively in a live browser across Mobile (`390×844`), Tablet (`768×1024` / `1024×768`), and Desktop (`1280×800` / `1440×900`):
1. Switch views (`Workspace` / `Models` / `Offline`) via clicks, bottom dock, and `1`/`2`/`3` keys.
2. Cycle all 3 themes (`T` key and header/rail buttons) and confirm reload persistence.
3. Toggle the desktop rail (`[`), open/close the mobile/tablet inspector drawer, and open/close the `?` shortcuts modal with `Escape`.
4. Confirm zero console errors and zero horizontal overflow throughout.
