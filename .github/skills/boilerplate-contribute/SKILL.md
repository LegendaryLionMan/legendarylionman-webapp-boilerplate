---
name: boilerplate-contribute
description: >-
  Promote a reusable bug fix, tool, CI improvement, UX pattern or optional
  MiniMax mmx safeguard discovered in a derived sibling web app back upstream
  to LegendaryLionMan/legendarylionman-webapp-boilerplate, so every sibling
  can receive it through boilerplate upgrades.
---

# Upstream Boilerplate Contribution Workflow (Sibling → Boilerplate)

Use this skill when work in a derived web app uncovers a fix or improvement that benefits **every** sibling, or when you are tempted to fork a `managed` boilerplate file (see `tools/boilerplate-manifest.json`).

## 1. Promote or Keep Local?

### Promote upstream
- Bugs in shared code: `tools/*.py` (security audit, QA capture, branding, icons, bootstrap), `src/<package>/{paths,mmx,bundler,cli}.py`, shared tests and CI workflows.
- Cross-device UX, accessibility, theming, PWA or offline-bundle patterns that are not tied to the app's content.
- Optional MiniMax `mmx 1.0.31+` safeguards (CLI flags, Windows quirks, retries, output parsing).
- Governance and tidiness rules, skills, and missing configuration hooks that would let a sibling avoid forking a managed file.

### Keep in the sibling
- App content, data pipelines, domain logic, stories, branding, screenshots and requirements.
- Anything that only one app needs, or theories without a test or reproduction.

## 2. Sanitize and Prove It

1. Replace app identifiers with the template's (`webapp_starter`, `WebApp Starter`, `webapp-starter`) so the fix renames cleanly into every sibling.
2. Never carry secrets, personal paths or private data; run `python tools/security_audit.py`.
3. Add a test in `tests/` that fails without the fix.

## 3. Deliver Upstream

1. In a boilerplate checkout, branch from `origin/main` as `learn/<short-topic>`.
2. Apply the generalized change, mirror skill edits in `.agents/skills/` and `.github/skills/` byte for byte, and add a CHANGELOG entry with `### Upgrade notes for derived projects`.
3. Run `python -m pytest tests/ -q`, `python tools/security_audit.py` and `python tools/boilerplate_upgrade.py registry --check`, then open a PR with `gh pr create`.
4. **Lightweight path** while busy in a sibling: open a *Boilerplate Learning Proposal* issue upstream (`.github/ISSUE_TEMPLATE/boilerplate_learning.md`) with the sibling repo, commit, file pointers and evidence.
5. After the release, roll it out with the `boilerplate-upgrade` skill (section 3).
