# Repository Structure & Multi-Agent Tidiness Policy

This policy keeps repositories organized when multiple humans, AI harnesses (Antigravity/Gemini, Claude Code, Codex, VS Code GitHub Copilot, Kilo Code, OpenCode, Hermes, MiniMax), and cloud sessions collaborate over time.

---

## 1. Canonical Directory Ownership

```text
<repo-root>/
├── AGENTS.md                       # Single canonical agent guide & invariants
├── CLAUDE.md                       # Thin pointer -> AGENTS.md (Claude Code)
├── GEMINI.md                       # Thin pointer -> AGENTS.md (Gemini / Antigravity)
├── README.md                       # Project showcase, screenshots & Quick Start
├── CHANGELOG.md                    # Keep a Changelog (SemVer release history)
├── SECURITY.md                     # Threat model & secret-handling rules
├── LICENSE                         # MIT License
├── pyproject.toml                  # Package metadata, CLI scripts & pytest config
├── .editorconfig                   # Cross-OS encoding & formatting rules
├── .gitignore                      # Excludes build, dist, caches, secrets & scratch
│
├── .agents/skills/<name>/SKILL.md  # Auto-discovered by Antigravity (local & cloud)
├── .github/
│   ├── copilot-instructions.md     # Thin pointer -> AGENTS.md (GitHub Copilot)
│   ├── skills/<name>/SKILL.md      # Byte-identical mirror of .agents/skills/
│   ├── workflows/ci.yml            # Automated CI (pytest + build + security_audit)
│   ├── CONTRIBUTING.md             # Contributor setup & PR checks
│   ├── PULL_REQUEST_TEMPLATE.md    # PR verification checklist
│   └── ISSUE_TEMPLATE/             # Structured bug & feature templates
│
├── src/<package>/                  # Production Python code (paths, bundler, cli, optional mmx)
├── site/                           # Zero-build frontend (index.html, styles.css, app.js)
├── tools/                          # Repo automation (bootstrap, branding, qa, security, harness)
├── tests/                          # Automated pytest unit, hygiene & Playwright E2E suite
├── docs/                           # TECHNICAL.md, USER_MANUAL.md, STRUCTURE-POLICY.md, HARNESS-RULES.md, header-banner.png
├── qa_screenshots/                 # Deterministic Playwright captures referenced in README.md
└── dist/                           # (gitignored) Generated standalone offline HTML builds
```

---

## 2. Mandatory Organization Rules

1. **One Canonical Source of Truth Per Document Class**:
   - Update `README.md`, `AGENTS.md`, `CHANGELOG.md`, `docs/TECHNICAL.md`, and `docs/USER_MANUAL.md` in place.
   - Never duplicate rules across `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md` — keep those as thin pointers to `AGENTS.md`.
2. **Strict Repo-Root Allowlist (Enforced in CI)**:
   - Only approved project files may live at repository root (`tests/test_project_hygiene.py` fails automatically if unlisted files appear at root).
3. **Ephemeral Scratch Goes Outside Tracked Folders**:
   - Place temporary test scripts, scratch JSON, debug dumps, or exploratory screenshots in the OS temp folder (`tempfile.gettempdir()`) or gitignored `.tmp/`. Delete scratch artifacts before finishing a session.
4. **Synced Skills Parity**:
   - Whenever updating a skill, update both `.agents/skills/<name>/SKILL.md` and `.github/skills/<name>/SKILL.md` identically so Antigravity, Copilot, Codex, OpenCode, and Kilo Code stay 100% aligned.
5. **Clean Multi-Agent Handoff**:
   - Before ending a turn or handing work to another model/harness:
     - Check `git status` — zero stray untracked clutter, `.log`, `.bak`, or `.tmp` files.
     - Run `python -m pytest tests/ -q` and `python tools/security_audit.py`.
     - Sync docs & `CHANGELOG.md` in the same commit cycle.

---

## 3. Forbidden Antipatterns (Never Repeat These)

| ID | Antipattern | Why It Hurts | Required Practice |
| :--- | :--- | :--- | :--- |
| **AP1** | Multiple `PLAN-*.md` or `*-v2.md` files at root | Next LLM reads stale plan & contradicts current design | Keep plans in harness artifacts or a single active doc; archive/delete superseded copies |
| **AP2** | `REPORT-*.md` / `NOTES-*.md` / `HANDOFF-*.md` at root | Pollutes root directory and goes stale immediately | Record lasting changes in `CHANGELOG.md` and `docs/TECHNICAL.md` |
| **AP3** | Ad-hoc `temp_*.py`, `debug_*.html`, `*.png` at root | Confuses users and leaks into commits | Use `tempfile.gettempdir()` or gitignored `.tmp/` and clean up before handoff |
| **AP4** | Orphan full-repo snapshot directories (`*-backup/`, `*-copy/`) | Massive bloat and duplicate symbol search noise | Rely on Git branches/tags — never copy folders inside the repo |
| **AP5** | Hardcoded user profile paths (`C:\Users\<user>\...`) | Breaks on other PCs, CI, and cloud sessions | Always use `src/<pkg>/paths.py` (`Path(__file__)`, `Path.home()`, `tempfile.gettempdir()`) |
| **AP6** | Divergent `.agents/skills/` vs `.github/skills/` | Different harnesses follow contradictory instructions | Edit both identically; verified automatically by `tests/test_project_hygiene.py` |
