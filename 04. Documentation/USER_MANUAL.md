# User Manual — WebApp Boilerplate

This guide explains how to instantiate a new project from `legendarylionman-webapp-boilerplate`, customize branding, run and bundle the app locally, work cleanly across multiple AI harnesses, and sync global harness rules.

---

## 1. Creating a New Project from This GitHub Template

### Option A — GitHub UI
1. Open `https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate`.
2. Click **Use this template → Create a new repository**.
3. Clone your new repository locally (or open it in a cloud dev session).

### Option B — GitHub CLI (`gh`)
```powershell
gh repo create my-new-studio --template LegendaryLionMan/legendarylionman-webapp-boilerplate --public --clone
cd my-new-studio
```

---

## 2. Bootstrapping Your Project in One Command

Install development dependencies and run `tools/bootstrap.py`:

```powershell
pip install -e ".[dev]"

# Preview changes safely first
python tools/bootstrap.py --name "Aura Studio" --slug aura-studio --description "My cross-device studio" --dry-run

# Apply rename, reset project-status.json (stage 00), BUG_REPORT.md & CHANGELOG.md, and render 04. Documentation/header-banner.png
python tools/bootstrap.py --name "Aura Studio" --slug aura-studio --description "My cross-device studio" --render-banner

# Re-install editable package under the new package name
pip install -e ".[dev]"
```

### Non-AI Web Apps (Disabling Optional MiniMax UI)
If your new project does **not** use MiniMax AI, pass `--without-mmx`:
```powershell
python tools/bootstrap.py --name "Budget Tracker" --slug budget-tracker --description "Offline personal finance app" --without-mmx --render-banner
```
This sets `data-mmx-enabled="false"` in `site/index.html` so the optional MiniMax panels stay hidden while `mmx.py` remains cleanly dormant if you ever opt in later.

### What Bootstrap Checks First
`tools/bootstrap.py` runs once, on a fresh copy of the boilerplate. It stops with exit code 2, before writing anything, when:
- the copy is already initialized;
- `src/<package>/` already exists;
- the slug is not a valid package name (lowercase words joined by single hyphens; not a Python keyword or standard-library module);
- `--version` is not `MAJOR.MINOR.PATCH`;
- the name contains a line break, `<`, `>` or `*/`.

Quotes and accented letters in the name or description are fine. Every generated JSON, TOML and Python file is parsed before the first write. If a write fails partway through, every file is restored.

### Connecting Release on Merge (Once per Repository)
Every pull request merged into the default branch is released automatically by `.github/workflows/auto-release.yml`. On GitHub, once per repository:
1. Protect the default branch (pull request + required CI checks).
2. Add the repository secret **`RELEASE_TOKEN`**: the owner's fine-grained personal access token with **Contents**, **Pull requests** and **Workflows** read and write. Reuse one token for all your repositories by adding each new repository to it.

Full steps, including the phone-browser route and what happens when the token expires: [`05. Go-Live/RELEASE.md` § 0](../05.%20Go-Live/RELEASE.md#0-one-time-github-setup-new-repository). Enter the token yourself on GitHub — never paste it into an AI chat.

---

## 3. Running, Bundling & Customizing Branding

| Mode | Command | Output / Scope |
| :--- | :--- | :--- |
| **Read-only local checks** | `cli status`, `cli doctor --strict`, `check_documentation.py`, `pytest`, `security_audit.py` | Inspects repo state without altering build artifacts or user files |
| **Standalone offline bundle** | `python -m webapp_starter.cli build` | Single zero-CDN `dist/<slug>-standalone.html` file with PWA tags stripped |
| **Loopback server (`127.0.0.1`)** | `python -m webapp_starter.cli serve --port 8765` | Local preview of `site/` bound strictly to `127.0.0.1` |
| **Deployed PWA** | Deploy `site/` over HTTPS | Enables `manifest.webmanifest`, `sw.js`, and installable offline cache |

```powershell
# Read-only local checks
python -m webapp_starter.cli status
python -m webapp_starter.cli doctor --strict
# Check this project even if its parent is named .tmp or dist.
python tools/check_documentation.py

# Update active lifecycle stage or focus in project-status.json
python -m webapp_starter.cli status --stage 02 --focus "Build primary workspace view"

# Build a standalone offline bundle in dist/ (fails loudly on external URLs)
python -m webapp_starter.cli build

# Start local loopback preview server (http://127.0.0.1:8765/)
python -m webapp_starter.cli serve --port 8765

# Re-render hero banner or PWA icons locally
python tools/render_branding.py
python tools/render_icons.py --accent "#f0c53c"
```

### Installing the App (PWA)

Once `site/` is deployed over HTTPS (or served locally with `python -m webapp_starter.cli serve`), Chrome and Edge offer **Install app** / **Add to Home screen**, and iOS Safari offers **Add to Home Screen**. `site/sw.js` precaches the shell, so the installed app also opens without a connection.

- Raise `VERSION` in `site/sw.js` after changing shell files, so installed copies fetch the new version. Each app only touches its own caches (named after its slug and path), so several apps on one origin keep working offline side by side.
- `tools/bootstrap.py` rewrites `name`, `short_name` and `description` in `site/manifest.webmanifest`; the icons keep the template brand mark until you re-run `tools/render_icons.py`.

### What the Offline Bundle Supports

`cli build` inlines a small, fixed subset and refuses everything else, so a build never ships a file that silently fetches or breaks:

- `<link rel="stylesheet">` in any attribute order. Its `media`, `title`, `id`, `class` and `nonce` are kept, and relative `url(...)` images and fonts in the CSS become `data:` URIs.
- `<script src>` with its `type="module"`, `nomodule`, `id` and `data-*` attributes. `defer`/`async` work only on module scripts: put classic scripts at the end of `<body>`. Inlined scripts must be self-contained: no `import` of other files.
- `<img src>`. A `?query` or `#fragment` on a local file is ignored.
- **Refused:** external or protocol-relative (`//cdn…`) references, `@import`, `srcset`, bare `image-set()` strings, `<source>`/`poster` media, `preload`/`icon` links outside the PWA block, alternate or `disabled` stylesheets, `ping`, `xlink:href`, a `<meta>` refresh, `import` left in scripts, and files outside `site/`.
- Markup inside comments, scripts, `<textarea>` and `<title>` is never rewritten. `fetch()` or `new Worker()` calls in your code cannot be detected: keep them out of offline builds.

---

## 4. Keyboard Shortcuts & Cross-Device Controls

| Shortcut / Control | Action |
| :--- | :--- |
| `1` / `2` / `3` | Switch between **Workspace**, **Models (Optional)**, and **Offline & QA** views |
| `T` | Cycle themes (`Midnight Gold` → `Daylight Slate` → `Tokyo Night`) |
| `[` | Collapse / expand the Desktop left navigation rail (`>= 1024px`) |
| `?` | Open the Keyboard Shortcuts dialog; while it is open no other shortcut reaches the page, Tab stays inside it, and closing it returns focus to where you were |
| `←` / `→`, `Home` / `End` | Move between the view tabs (top tabs or mobile dock) and select them; Tab reaches only the selected tab |
| `Esc` | Close the uppermost open layer only: the dialog, then the inspector drawer, then a toast |

The inspector drawer (below 1200px) is modal while open: focus moves into it and the page behind it cannot be reached or scrolled; tap beside it or press Esc to close it. When it is closed it is out of the Tab order entirely. Resizing across 1200px closes the drawer and docks the inspector cleanly.

### Running a MiniMax Prompt Exactly as Typed

> [!WARNING]
> Always test with `--dry-run` first so you inspect exact arguments before spending API credits on a live request.

The **MiniMax Command Preview** never puts your prompt inside a shell command. **Save prompt.txt** downloads exactly what you typed as UTF-8, and **Copy Command** copies a command that reads that file:

```powershell
# Preview exact mmx arguments without calling the API
python -m webapp_starter.cli mmx image --prompt-file prompt.txt --dry-run

# Live request (spends API credits and writes asset.jpg)
python -m webapp_starter.cli mmx image --prompt-file prompt.txt --out asset.jpg
```

Quotes, apostrophes, line breaks, `%`, `^` and accents arrive unchanged in every shell. On Windows the npm `mmx.cmd` shim is bypassed, and its Node script is started directly, because `cmd.exe` would rewrite those characters.

---

## 5. Working Across Multiple AI Harnesses & Cloud Sessions

This repository works cleanly with **Antigravity / Gemini**, **Claude Code**, **OpenAI Codex**, **VS Code GitHub Copilot**, **Kilo Code**, **OpenCode**, **Hermes**, and **MiniMax**:
- Every harness automatically discovers its entry guide (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md`) and points to the single canonical rulebook (`AGENTS.md` + `04. Documentation/STRUCTURE-POLICY.md`), plus `project-status.json` for `00`–`05` lifecycle handoffs.
- Reusable skills live identically in `.agents/skills/` and `.github/skills/` and are parity-checked by `pytest`.
- To apply your global engineering rules at the **harness level** on any PC or cloud workstation:

  > [!WARNING]
  > Run `--dry-run` first to review target config files in your home folder before writing changes.

  ```powershell
  # Preview changes without writing outside the repository
  python tools/install_harness_rules.py --dry-run
  python tools/install_harness_rules.py --check

  # Write delimited standards blocks (or --uninstall to remove them cleanly)
  python tools/install_harness_rules.py
  ```
  Pass `--uninstall` at any time to cleanly remove the delimited standards block without touching your other notes. Only the text between the markers ever changes: the rest of each file keeps its exact bytes, and a file with broken or duplicated markers is reported as `error` and left alone.

---

## 6. Keeping Your Project in Sync with the Boilerplate

Projects bootstrapped from this template record the boilerplate version they started from. When the boilerplate releases a fix or enhancement:

```powershell
# Which boilerplate version am I on, and is there a newer one?
python tools/boilerplate_upgrade.py version

# What changed, and what do I need to do by hand?
python tools/boilerplate_upgrade.py upgrade --check

# Which files would change (managed / merge / project-owned)?
python tools/boilerplate_upgrade.py upgrade --plan

# Merge the changes on a new branch, renamed to your package
python tools/boilerplate_upgrade.py upgrade --apply
```

Your own files — README, CHANGELOG, `site/`, `pyproject.toml`, the `00`–`03` stage docs, branding and screenshots — are never touched; the upgrade notes describe any manual follow-up for them. If a merge leaves conflict markers, resolve them and run `python tools/boilerplate_upgrade.py adopt --version <X.Y.Z>`. Projects created before lineage tracking start with `adopt` as well.

- **`unverified`**: a project created with GitHub's *Use this template* (or from a downloaded archive) cannot prove which boilerplate commit it started from. Run `python tools/boilerplate_upgrade.py verify --write` once: it finds the upstream commit whose managed files match yours and records it. Until then `upgrade --apply` refuses to merge, because a wrong base could overwrite your changes.
- **`partial`**: `upgrade --apply --managed-only` brought only the managed files; the merge files (`AGENTS.md`, `ci.yml`, `cli.py`, …) are listed as pending and your recorded version stays where it was. Run `upgrade --apply` without the flag to finish.

To show your public project in the boilerplate's **Built with This Boilerplate** gallery, open a PR upstream that adds it to `tools/siblings.json` (see `04. Documentation/PROJECTS.md`).

Once it is registered, the README of your project ends with a **Related repos** section that links the boilerplate and the other public siblings. The boilerplate maintainer renders it with `python tools/boilerplate_upgrade.py related --repo OWNER/NAME --dir <checkout> --write`; `fleet` reports `missing` or `stale` when a section has to be rendered again.
