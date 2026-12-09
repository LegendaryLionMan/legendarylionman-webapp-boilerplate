# Contributing to WebApp Starter

Thanks for contributing! This repository is designed to stay clean across humans, cloud sessions, and multiple AI coding harnesses.

## Local Setup

```powershell
pip install -e ".[dev]"
python -m playwright install chromium
```

## Mandatory Verification Before Opening a PR

1. `python -m webapp_starter.cli doctor`
2. `python -m webapp_starter.cli build`
3. `python -m pytest tests/ -q` (runs unit, hygiene, root-tidiness, skill-parity, and Playwright E2E tests)
4. `python tools/qa_capture.py` (when UI/UX changed — visually inspect `qa_screenshots/*.png`)
5. `python tools/security_audit.py`

## Standards

- Follow [`AGENTS.md`](../AGENTS.md) and [`docs/STRUCTURE-POLICY.md`](../docs/STRUCTURE-POLICY.md): zero stray files at repo root, zero hardcoded personal paths (`C:\Users\<user>\...`), zero committed secrets.
- Keep `.agents/skills/` and `.github/skills/` byte-for-byte identical.
- Update `README.md`, `CHANGELOG.md`, `docs/`, and matching skills in the same commit cycle.
