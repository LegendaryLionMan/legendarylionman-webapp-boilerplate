# Agent Skill Inventory

Reusable workflow skills live identically in `.agents/skills/` (Antigravity / Gemini, Codex, OpenCode) and `.github/skills/` (GitHub Copilot / Kilo Code). `tests/test_project_hygiene.py` enforces byte-for-byte parity between both directories.

| Skill | Canonical Path | Reusable Scope |
| :--- | :--- | :--- |
| **`webapp-bootstrap`** | [`.agents/skills/webapp-bootstrap/SKILL.md`](../.agents/skills/webapp-bootstrap/SKILL.md) | Instantiate and rebrand a new project (`tools/bootstrap.py`, `tools/branding.json`, `tools/render_branding.py`, `tools/render_icons.py`, `tools/install_harness_rules.py`). |
| **`webapp-mobile-tablet-ux`** | [`.agents/skills/webapp-mobile-tablet-ux/SKILL.md`](../.agents/skills/webapp-mobile-tablet-ux/SKILL.md) | Maintain Mobile, Tablet, and Desktop 3-Pane UX, zero-FOUC theming, accessibility, shortcuts, Chrome Reading Mode metadata, installable PWA, and offline HTML bundling. |
| **`webapp-mmx-multimodal`** | [`.agents/skills/webapp-mmx-multimodal/SKILL.md`](../.agents/skills/webapp-mmx-multimodal/SKILL.md) | Optional MiniMax `mmx 1.0.31+` model matrix (`M4`, `H3-Image`, `H3`, `speech-2.8-hd`, `asr-1.0`, `VLM`, `music-3.0`), Windows CLI safeguards, and quota preflight. |
| **`webapp-qa-validation`** | [`.agents/skills/webapp-qa-validation/SKILL.md`](../.agents/skills/webapp-qa-validation/SKILL.md) | Run full `pytest`, multi-viewport `tools/qa_capture.py`, `tools/security_audit.py`, visual screenshot review, and live browser checks. |
| **`security-and-deps`** | [`.agents/skills/security-and-deps/SKILL.md`](../.agents/skills/security-and-deps/SKILL.md) | Run blocking `tools/security_gate.py` (credentials check, `.gitignore` verification, SBOM), manage `.security-ignore.json` waivers, and inspect/toggle opt-in dependency PRs (`tools/deps_check.py`). |
| **`boilerplate-upgrade`** | [`.agents/skills/boilerplate-upgrade/SKILL.md`](../.agents/skills/boilerplate-upgrade/SKILL.md) | Compare a project's recorded boilerplate version with the latest release, read upgrade notes, apply manifest-classified 3-way upgrades on a branch, adopt lineage, and roll common fixes out to all siblings (`tools/boilerplate_upgrade.py`). |
| **`boilerplate-contribute`** | [`.agents/skills/boilerplate-contribute/SKILL.md`](../.agents/skills/boilerplate-contribute/SKILL.md) | Promote a reusable fix or improvement from a sibling app upstream (`learn/<topic>` PR or *Boilerplate Learning Proposal* issue) so every sibling receives it. |
| **`maintain-project-docs`** | [`.agents/skills/maintain-project-docs/SKILL.md`](../.agents/skills/maintain-project-docs/SKILL.md) | Enforce automatic documentation sync, `00–05` stage hygiene, mirrored skill parity, and the SemVer Git tag + GitHub Release gate. |
