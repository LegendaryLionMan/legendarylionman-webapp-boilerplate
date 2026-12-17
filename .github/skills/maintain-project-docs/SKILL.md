---
name: maintain-project-docs
description: >-
  Enforce the automatic documentation sync gate (README.md, AGENTS.md,
  CHANGELOG.md, 04. Documentation/, and byte-identical .agents/skills/ & .github/skills/),
  clear technical writing & accessible visuals checks (`tools/check_documentation.py`),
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
| **Any doc, HTML, or UI change** | 1. Follow `04. Documentation/WRITING-GUIDE.md`, `VISUAL-GUIDE.md`, and `GLOSSARY.md`.<br>2. Run `python tools/check_documentation.py` (blocking) and `python tools/check_documentation.py --advisory` (review tips). |
| **Any skill edit** | Keep `.agents/skills/<name>/SKILL.md` and `.github/skills/<name>/SKILL.md` **byte-for-byte identical** (`tests/test_project_hygiene.py` enforces parity). |
| **Git push / release** | Follow Section 3 (SemVer Version Bump &amp; GitHub Release Gate). |

## 2. Multi-Agent Tidy Handoff Checklist

Before finishing a session or handing off to another harness/LLM:
1. Delete any temporary scratch scripts, debug HTML, `.log`, `.bak`, or ad-hoc screenshots — repo root must stay spotless (`04. Documentation/STRUCTURE-POLICY.md` rules `AP1–AP6`).
2. Keep `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` as thin pointers to `AGENTS.md` (never duplicate rule text), and keep `project-status.json` current.
3. Run `python tools/check_documentation.py`, `python -m pytest tests/ -q`, and `python tools/security_audit.py` and confirm clean `git status`.

## 3. Release on Merge (any harness)

Every pull request merged into the default branch publishes a release: fewer than 5 pull requests in the release → patch (`v1.4.2` → `v1.4.3`), 5 or more → minor (`v1.4.3` → `v1.5.0`); the major number changes only with the owner's approval (Actions → *Release on merge* → Run workflow → `bump: major`).
1. In each pull request write the change under `## [Unreleased]` in `CHANGELOG.md` (plus `### Upgrade notes for derived projects` when siblings must act). Never edit version numbers, push tags or run `gh release create`; CI rejects a pull request that changes the version.
2. After the merge `.github/workflows/auto-release.yml` (`tools/auto_release.py`, configured by `tools/release.json`) bumps every version field, rolls the CHANGELOG, opens and merges `release: vX.Y.Z`, tags it and starts the publish workflows.
3. Check the runs passed and pull `main` before new work. A new version field goes into `tools/release.json` (`files`), never into a hand edit.
