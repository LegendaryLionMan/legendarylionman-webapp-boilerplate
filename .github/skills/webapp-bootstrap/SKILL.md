---
name: webapp-bootstrap
description: >-
  Instantiate and customize a new web app or multimodal AI studio from
  legendarylionman-webapp-boilerplate using tools/bootstrap.py, tools/branding.json,
  tools/render_branding.py, and tools/install_harness_rules.py. Use when starting
  a new repository from this template or rebranding an existing scaffold.
---

# WebApp Bootstrap & Rebranding Guide

Follow these steps whenever creating a new project from this template:

## 1. Preview & Run the Bootstrap Initializer

```powershell
pip install -e ".[dev]"

# Preview all planned renames without modifying files
python tools/bootstrap.py --name "My Studio" --slug my-studio --description "Cross-device web studio" --dry-run

# Apply renames, reset project-status.json (stage 00), BUG_REPORT.md & CHANGELOG.md, and render 04. Documentation/header-banner.png
python tools/bootstrap.py --name "My Studio" --slug my-studio --description "Cross-device web studio" --render-banner
```

- **Runs once, on a fresh copy**: bootstrap refuses an already-initialized checkout, an existing `src/<package>/`, invalid slugs (single-hyphen lowercase words; no Python keyword or standard-library module), a non-`MAJOR.MINOR.PATCH` `--version`, and names with line breaks, `<`, `>` or `*/`. It refuses before writing, exits with code 2, and leaves the copy untouched. Quotes and Unicode in name and description are escaped per file type. A failed write rolls back every file.
- **Boilerplate lineage**: bootstrap records the boilerplate version in `project-status.json`. The `revision` is marked `verified` only when the checkout is the release tag's commit or a clone of the boilerplate on an upstream commit. A *Use this template* copy or an archive gets `verified: false`: after the first commit, run `python tools/boilerplate_upgrade.py verify --write` so later upgrades merge from the right base.
- **Non-AI web apps**: Add `--without-mmx` to set `data-mmx-enabled="false"` in `site/index.html` and keep MiniMax AI panels hidden while leaving `mmx.py` cleanly dormant.
- **Re-install editable package** under your new package name after bootstrapping:
  ```powershell
  pip install -e ".[dev]"
  ```

## 2. Customize Signature Hero Banner (`1120×360 @ 2x`) & PWA Icons

Edit `tools/branding.json` (eyebrow, `title_white`, `title_gold`, `subtitle`, `description`, `pills`, `version`, `device_badge`, `status_right`), then run:

```powershell
python tools/render_branding.py
```

Visually inspect `04. Documentation/header-banner.png` at 1:1 scale to confirm balanced typography, crisp contrast, and zero clipped text.

`tools/bootstrap.py` rewrites `name`, `short_name` and `description` in `site/manifest.webmanifest`. The icons in `site/icons/` keep the template brand mark; after changing the mark in `site/index.html`, re-render them and raise `VERSION` in `site/sw.js`:

```powershell
python tools/render_icons.py --accent "#f0c53c"
```

## 3. Optional: Sync Global Harness Rules

To install your global engineering rules across Antigravity/Gemini, Claude Code, Codex, OpenCode, and Kilo Code on a new workstation or cloud session:

```powershell
python tools/install_harness_rules.py
python tools/install_harness_rules.py --check
```

## 4. Verify the New Project

Run the documentation check from the generated app root, including when testing inside a scratch directory.

```powershell
python tools/check_documentation.py
python -m <pkg>.cli status
python -m <pkg>.cli doctor
python -m <pkg>.cli build
python -m pytest tests/ -q
python tools/qa_capture.py
python tools/security_audit.py
```
