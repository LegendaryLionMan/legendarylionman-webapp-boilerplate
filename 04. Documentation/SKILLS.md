# Agent Skill Inventory

Reusable workflow skills live identically in `.agents/skills/` (Antigravity / Gemini, Codex, OpenCode) and `.github/skills/` (GitHub Copilot / Kilo Code). `tests/test_project_hygiene.py` enforces byte-for-byte parity between both directories.

| Skill | Canonical Path | Reusable Scope |
| :--- | :--- | :--- |
| **`webapp-bootstrap`** | [`.agents/skills/webapp-bootstrap/SKILL.md`](../.agents/skills/webapp-bootstrap/SKILL.md) | Instantiate and rebrand a new project (`tools/bootstrap.py`, `tools/branding.json`, `tools/render_branding.py`, `tools/render_icons.py`, `tools/install_harness_rules.py`). |
| **`webapp-mobile-tablet-ux`** | [`.agents/skills/webapp-mobile-tablet-ux/SKILL.md`](../.agents/skills/webapp-mobile-tablet-ux/SKILL.md) | Maintain Mobile, Tablet, and Desktop 3-Pane UX, zero-FOUC theming, accessibility, shortcuts, Chrome Reading Mode metadata, installable PWA, and offline HTML bundling. |
| **`webapp-mmx-multimodal`** | [`.agents/skills/webapp-mmx-multimodal/SKILL.md`](../.agents/skills/webapp-mmx-multimodal/SKILL.md) | Optional MiniMax `mmx 1.0.31+` model matrix (`M4`, `H3-Image`, `H3`, `speech-2.8-hd`, `asr-1.0`, `VLM`, `music-3.0`), Windows CLI safeguards, and quota preflight. |
| **`webapp-qa-validation`** | [`.agents/skills/webapp-qa-validation/SKILL.md`](../.agents/skills/webapp-qa-validation/SKILL.md) | Run full `pytest`, multi-viewport `tools/qa_capture.py`, `tools/security_audit.py`, visual screenshot review, and live browser checks. |
| **`maintain-project-docs`** | [`.agents/skills/maintain-project-docs/SKILL.md`](../.agents/skills/maintain-project-docs/SKILL.md) | Enforce automatic documentation sync, `00–05` stage hygiene, mirrored skill parity, and the SemVer Git tag + GitHub Release gate. |
