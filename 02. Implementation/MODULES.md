# Core & Optional Modules

The portable Python core (`paths.py`, `bundler.py`, `cli.py`) and zero-build cross-device `site/` UI are enabled by default. Optional modules stay cleanly decoupled so projects only pay for capabilities they adopt.

| Module | Status | Source | Verification Command |
| :--- | :--- | :--- | :--- |
| **Portable Paths & CLI** | Core (default) | [`src/webapp_starter/paths.py`](../src/webapp_starter/paths.py), [`cli.py`](../src/webapp_starter/cli.py) | `python -m webapp_starter.cli doctor` and `python -m pytest tests/test_cli_and_bundler.py -q` |
| **Autonomous Offline Bundler** | Core (default) | [`src/webapp_starter/bundler.py`](../src/webapp_starter/bundler.py) | `python -m webapp_starter.cli build` |
| **Cross-Device 3-Pane Web UI** | Core (default) | [`site/`](../site/) | `python -m pytest tests/test_e2e_browser.py -q` and `python tools/qa_capture.py` |
| **MiniMax `mmx 1.0.31+` Multimodal AI** | Optional (opt-in / `--without-mmx` to hide UI) | [`src/webapp_starter/mmx.py`](../src/webapp_starter/mmx.py) | `python -m pytest tests/test_mmx.py -q` and `python -m webapp_starter.cli doctor --require-mmx` |
| **Installable PWA (Manifest, Service Worker & Icons)** | Core (default) | [`site/manifest.webmanifest`](../site/manifest.webmanifest), [`site/sw.js`](../site/sw.js), [`site/icons/`](../site/icons/), [`tools/render_icons.py`](../tools/render_icons.py) | `python tools/render_icons.py` and `python -m pytest tests/test_e2e_browser.py -q` |
| **Branding Banner Renderer** | Optional tooling | [`tools/render_branding.py`](../tools/render_branding.py), [`tools/branding.json`](../tools/branding.json) | `python tools/render_branding.py` |
| **Boilerplate Lineage, Upgrades &amp; Sibling Fleet** | Core tooling | [`tools/boilerplate_upgrade.py`](../tools/boilerplate_upgrade.py), [`tools/boilerplate-manifest.json`](../tools/boilerplate-manifest.json), [`tools/siblings.json`](../tools/siblings.json) | `python tools/boilerplate_upgrade.py version` and `python -m pytest tests/test_boilerplate_upgrade.py -q` |
| **Global Harness Rules Sync** | Optional tooling | [`tools/install_harness_rules.py`](../tools/install_harness_rules.py) | `python tools/install_harness_rules.py --check` |

## Optional MiniMax `mmx 1.0.31+` Policy

- **Non-AI projects**: Run `python tools/bootstrap.py ... --without-mmx` to set `data-mmx-enabled="false"` on `<html>` in `site/index.html`. Optional AI panels stay hidden and `cli doctor` exits `0` without `mmx` installed.
- **AI studios**: Keep `data-mmx-enabled="true"`, verify with `python -m webapp_starter.cli doctor --require-mmx`, and route **all** MiniMax calls through `src/webapp_starter/mmx.py`:
  - Pinned models: `MiniMax-M4` (`MiniMax-M3.1-Flash` fast), `MiniMax-H3-Image`, `MiniMax-H3`, `speech-2.8-hd` (+ direct `t2a_v2` HTTPS on Windows), `asr-1.0`, `MiniMax-VLM`, and `music-3.0` (blocking `music-2.6` and older).
  - Read [`webapp-mmx-multimodal`](../.agents/skills/webapp-mmx-multimodal/SKILL.md) before modifying MiniMax behavior.
