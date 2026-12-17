# Repository Structure & Multi-Agent Tidiness Policy

This policy keeps repositories organized when multiple humans, AI harnesses (Antigravity/Gemini, Claude Code, Codex, VS Code GitHub Copilot, Kilo Code, OpenCode, Hermes, MiniMax), and cloud sessions collaborate over time.

---

## 1. Canonical Directory Ownership

```text
<repo-root>/
├── project-status.json             # Active lifecycle stage (00-05) & current focus manifest
├── AGENTS.md                       # Single canonical agent guide & invariants
├── CLAUDE.md                       # Thin pointer -> AGENTS.md (Claude Code)
├── GEMINI.md                       # Thin pointer -> AGENTS.md (Gemini / Antigravity)
├── README.md                       # Project showcase, screenshots & Quick Start
├── CHANGELOG.md                    # Keep a Changelog (SemVer release history)
├── SECURITY.md                     # Threat model & secret-handling rules
├── LICENSE                         # MIT License
├── pyproject.toml                  # Package metadata, CLI scripts & pytest config
├── .editorconfig                   # Cross-OS encoding & formatting rules
├── .gitattributes                  # LF line endings, binary assets & Linguist hints
├── .gitignore                      # Excludes build, dist, caches, secrets & scratch
│
├── 00. Requirements/               # REQUIREMENTS.md (product brief & stable requirement IDs)
├── 01. Planning/                   # PLAN.md (milestones & decisions), IDEAS.md & PROJECT-REVIEW.md (sibling review)
├── 02. Implementation/             # README.md (source map) & MODULES.md (core + optional mmx)
├── 03. Testing/                    # TESTING.md (evidence matrix) & BUG_REPORT.md (debug log)
├── 04. Documentation/              # TECHNICAL.md, USER_MANUAL.md, WRITING-GUIDE.md, VISUAL-GUIDE.md, GLOSSARY.md (+ optional GLOSSARY-LOCAL.md), STRUCTURE-POLICY.md, HARNESS-RULES.md, SKILLS.md, BOILERPLATE-UPGRADES.md, PROJECTS.md, header-banner.png
├── 05. Go-Live/                    # RELEASE.md (SemVer release & publishing checklist)
│
├── .agents/skills/<name>/SKILL.md  # Auto-discovered by Antigravity (local & cloud)
├── .github/
│   ├── copilot-instructions.md     # Thin pointer -> AGENTS.md (GitHub Copilot)
│   ├── skills/<name>/SKILL.md      # Byte-identical mirror of .agents/skills/
│   ├── workflows/ci.yml            # CI: Ubuntu + Windows matrix, Playwright E2E job, security_audit
│   ├── workflows/release.yml       # Attach the standalone offline HTML to each GitHub Release
│   ├── workflows/fleet-check.yml   # Weekly sibling lineage/CI check (boilerplate repo only)
│   ├── dependabot.yml              # Weekly GitHub Actions + pip updates
│   ├── CONTRIBUTING.md             # Contributor setup & PR checks
│   ├── PULL_REQUEST_TEMPLATE.md    # PR verification checklist
│   └── ISSUE_TEMPLATE/             # Structured bug & feature templates
│
├── src/<package>/                  # Production Python code (paths, bundler, cli, optional mmx)
├── site/                           # Zero-build frontend (index.html, styles.css, app.js, manifest.webmanifest, sw.js, icons/)
├── tools/                          # Repo automation (bootstrap, branding, icons, qa, check_documentation, security, harness, boilerplate lineage & siblings)
├── tests/                          # Automated pytest unit, hygiene & Playwright E2E suite
├── qa_screenshots/                 # Deterministic Playwright captures referenced in README.md
└── dist/                           # (gitignored) Generated standalone offline HTML builds
```

---

## 2. Mandatory Organization Rules

1. **One Canonical Source of Truth Per Document Class**:
   - Update `README.md`, `AGENTS.md`, `CHANGELOG.md`, `04. Documentation/TECHNICAL.md`, and `04. Documentation/USER_MANUAL.md` in place.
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
     - Run `python -m pytest tests/ -q`, `python tools/check_documentation.py`, and `python tools/security_audit.py`.
     - Skip scratch folders inside the checked project. Keep the checks active when an ancestor has the same name.
     - Keep Git metadata intact. A linked worktree uses a `.git` file in place of a `.git` directory.
     - Sync docs, glossary terms, & `CHANGELOG.md` in the same commit cycle.

---

## 3. Forbidden Antipatterns (Never Repeat These)

| ID | Antipattern | Why It Hurts | Required Practice |
| :--- | :--- | :--- | :--- |
| **AP1** | Multiple `PLAN-*.md` or `*-v2.md` files at root | Next LLM reads stale plan & contradicts current design | Keep the single active plan in `01. Planning/PLAN.md` and ideas in `01. Planning/IDEAS.md` |
| **AP2** | `REPORT-*.md` / `NOTES-*.md` / `HANDOFF-*.md` at root | Pollutes root directory and goes stale immediately | Log defects/handoffs in `03. Testing/BUG_REPORT.md` and lasting changes in `CHANGELOG.md` / `04. Documentation/TECHNICAL.md` |
| **AP3** | Ad-hoc `temp_*.py`, `debug_*.html`, `*.png` at root | Confuses users and leaks into commits | Use `tempfile.gettempdir()` or gitignored `.tmp/` and clean up before handoff |
| **AP4** | Orphan full-repo snapshot directories (`*-backup/`, `*-copy/`) | Massive bloat and duplicate symbol search noise | Rely on Git branches/tags — never copy folders inside the repo |
| **AP5** | Hardcoded user profile paths (`C:\Users\<user>\...`) | Breaks on other PCs, CI, and cloud sessions | Always use `src/<pkg>/paths.py` (`Path(__file__)`, `Path.home()`, `tempfile.gettempdir()`) |
| **AP6** | Divergent `.agents/skills/` vs `.github/skills/` | Different harnesses follow contradictory instructions | Edit both identically; verified automatically by `tests/test_project_hygiene.py` |
