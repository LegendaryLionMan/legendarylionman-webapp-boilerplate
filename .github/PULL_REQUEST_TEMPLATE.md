## Summary

Describe what this PR changes in 1–3 sentences.

## Type of Change

- [ ] Feature
- [ ] Bug fix
- [ ] UI / Responsive UX (Mobile / Tablet / Desktop)
- [ ] Documentation / Agent Skills
- [ ] Refactor / Tooling / CI

## Verification Checklist

- [ ] `python -m webapp_starter.cli doctor` passed
- [ ] `python -m webapp_starter.cli build` produced a clean offline bundle
- [ ] `python -m pytest tests/ -q` passed (unit + hygiene + Playwright E2E)
- [ ] `python tools/security_audit.py` reported 0 secrets / 0 hardcoded user paths
- [ ] Visually inspected `qa_screenshots/*.png` (if UI changed) and `docs/header-banner.png` (if branding changed)
- [ ] Repo root is tidy (no stray `REPORT-*.md`, `PLAN-*.md`, logs, or scratch files)
- [ ] Updated `README.md`, `AGENTS.md`, `CHANGELOG.md`, `docs/`, and synced `.agents/skills/` + `.github/skills/` (if applicable)
