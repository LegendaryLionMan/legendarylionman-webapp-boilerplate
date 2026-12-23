## Summary

Describe what this PR changes in 1–3 sentences.

## Type of Change

- [ ] Feature
- [ ] Bug fix
- [ ] UI / Responsive UX (Mobile / Tablet / Desktop)
- [ ] Documentation / Agent Skills
- [ ] Refactor / Tooling / CI

## Verification Checklist

- [ ] `cargo run --locked -- status` and `cargo run --locked -- doctor --strict` passed
- [ ] `cargo run --locked -- build` produced a clean offline bundle
- [ ] `cargo test --locked` and `cargo run --locked -- qa --capture` passed (unit tests and Chromium browser QA)
- [ ] `cargo run --locked -- audit` and `cargo run --locked --bin security -- --offline --fail-on high` passed
- [ ] `cargo run --locked --bin deps-check -- --offline --markdown` and `cargo run --locked -- upgrade registry --check` passed
- [ ] Visually inspected `qa_screenshots/*.png` (if UI changed) and `04. Documentation/header-banner.png` (if branding changed)
- [ ] Behavior changes carry a CHANGELOG entry under `[Unreleased]` with `### Upgrade notes for derived projects` (what siblings must do)
- [ ] Repo root is tidy (no stray `REPORT-*.md`, `PLAN-*.md`, logs, or scratch files)
- [ ] Updated `README.md`, `AGENTS.md`, `CHANGELOG.md`, `04. Documentation/`, and synced `.agents/skills/` + `.github/skills/` (if applicable)
