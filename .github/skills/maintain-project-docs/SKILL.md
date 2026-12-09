---
name: maintain-project-docs
description: >-
  Enforce the automatic documentation sync gate (README.md, AGENTS.md,
  CHANGELOG.md, 04. Documentation/, and byte-identical .agents/skills/ & .github/skills/),
  multi-agent repository tidiness before handoff, and the SemVer Git tag +
  GitHub Release gate before pushing. Use automatically on every code, UI, CLI,
  tool, or release change.
---

# Automatic Documentation Sync, Tidy Handoff & Release Gate

Apply this skill **automatically on every code, UI, CLI, or configuration change** without waiting to be asked.

## 1. Change-to-Documentation Trigger Matrix

| What Changed | Required Updates (Same Commit Cycle) |
| :--- | :--- |
| **UI layout, themes, shortcuts, or offline bundler** (`site/`, `bundler.py`) | 1. Run `python tools/qa_capture.py` and visually inspect `qa_screenshots/*.png`.<br>2. Update `README.md` preview captions, `04. Documentation/USER_MANUAL.md`, and `webapp-mobile-tablet-ux/SKILL.md`. |
| **CLI commands, paths, or optional MiniMax `mmx` policy** (`src/<pkg>/`) | 1. Update `README.md` Quick Start &amp; model matrix, `AGENTS.md`, `04. Documentation/TECHNICAL.md`, and `webapp-mmx-multimodal/SKILL.md`. |
| **Tools, bootstrap, branding, or global harness rules** (`tools/`, `04. Documentation/HARNESS-RULES.md`) | 1. Update `README.md`, `04. Documentation/USER_MANUAL.md`, `04. Documentation/STRUCTURE-POLICY.md`, and `webapp-bootstrap/SKILL.md`.<br>2. Re-run `python tools/render_branding.py` if banner metadata changed. |
| **Any skill edit** | Keep `.agents/skills/<name>/SKILL.md` and `.github/skills/<name>/SKILL.md` **byte-for-byte identical** (`tests/test_project_hygiene.py` enforces parity). |
| **Git push / release** | Follow Section 3 (SemVer Version Bump &amp; GitHub Release Gate). |

## 2. Multi-Agent Tidy Handoff Checklist

Before finishing a session or handing off to another harness/LLM:
1. Delete any temporary scratch scripts, debug HTML, `.log`, `.bak`, or ad-hoc screenshots — repo root must stay spotless (`04. Documentation/STRUCTURE-POLICY.md` rules `AP1–AP6`).
2. Keep `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` as thin pointers to `AGENTS.md` (never duplicate rule text), and keep `project-status.json` current.
3. Run `python -m pytest tests/ -q` and `python tools/security_audit.py` and confirm clean `git status`.

## 3. Mandatory SemVer Version Bump & GitHub Release Gate

Before pushing a release to `origin`:
1. Always default to `+1` patch increments (e.g. `v1.0.0 -> v1.0.1`) unless the user chooses a major/minor jump; proactively recommend a bigger release jump whenever a batch of changes is substantial enough to warrant it.
2. Sync the new version across:
   - `pyproject.toml`
   - `src/webapp_starter/__init__.py`
   - `tools/branding.json` (and regenerate `04. Documentation/header-banner.png` via `python tools/render_branding.py`)
   - `site/index.html`
   - `README.md` (release badge &amp; link)
   - `CHANGELOG.md` (dated `## [vX.Y.Z] - YYYY-MM-DD` section)
3. Commit, push `main` + annotated tag `vX.Y.Z`, and publish via `gh release create vX.Y.Z --title "..." --notes "..."`.
