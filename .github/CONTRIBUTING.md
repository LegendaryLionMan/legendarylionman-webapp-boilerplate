# Contributing to WebApp Starter

Thanks for contributing! This repository is designed to stay clean across humans, cloud sessions, and multiple AI coding harnesses.

## Local Setup

```powershell
pip install -e ".[dev]"
python -m playwright install chromium
```

## Mandatory Verification Before Opening a PR

1. `python -m webapp_starter.cli status`
2. `python -m webapp_starter.cli doctor`
3. `python -m webapp_starter.cli build`
4. `python -m pytest tests/ -q` (runs unit, hygiene, root-tidiness, skill-parity, and Playwright E2E tests)
5. `python tools/qa_capture.py` (when UI/UX changed — visually inspect `qa_screenshots/*.png`)
6. `python tools/security_audit.py`
7. `python tools/boilerplate_upgrade.py registry --check` (after editing `tools/siblings.json`, run `--write`)

A fix that every sibling project needs belongs here first: see the `boilerplate-contribute` skill and the *Boilerplate Learning Proposal* issue template.

## Standards

- Follow [`AGENTS.md`](../AGENTS.md) and [`04. Documentation/STRUCTURE-POLICY.md`](../04.%20Documentation/STRUCTURE-POLICY.md): zero stray files at repo root, zero hardcoded personal paths (`C:\Users\<user>\...`), zero committed secrets.
- Keep `.agents/skills/` and `.github/skills/` byte-for-byte identical.
- Update `README.md`, `CHANGELOG.md`, `04. Documentation/`, and matching skills in the same commit cycle.
