## Summary

Describe what this PR changes in 1–3 sentences.

## Type of Change

- [ ] Feature
- [ ] Bug fix
- [ ] UI / Responsive UX (Mobile / Tablet / Desktop)
- [ ] Documentation / Agent Skills
- [ ] Refactor / Tooling / CI

## Verification Checklist

- [ ] `python -m webapp_starter.cli status` and `doctor` passed
- [ ] `python -m webapp_starter.cli build` produced a clean offline bundle
- [ ] `python -m pytest tests/ -q` passed (unit + hygiene + Playwright E2E)
- [ ] `python tools/security_audit.py` reported 0 secrets / 0 hardcoded user paths
- [ ] Visually inspected `qa_screenshots/*.png` (if UI changed) and `04. Documentation/header-banner.png` (if branding changed)
- [ ] Behavior changes carry a CHANGELOG entry with `### Upgrade notes for derived projects` (what siblings must do)
- [ ] Repo root is tidy (no stray `REPORT-*.md`, `PLAN-*.md`, logs, or scratch files)
- [ ] Updated `README.md`, `AGENTS.md`, `CHANGELOG.md`, `04. Documentation/`, and synced `.agents/skills/` + `.github/skills/` (if applicable)
