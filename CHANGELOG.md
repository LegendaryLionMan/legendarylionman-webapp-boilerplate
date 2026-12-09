# Changelog

All notable changes to **WebApp Starter** (`legendarylionman-webapp-boilerplate`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [v1.0.0] - 2026-12-09

### Added
- **Portable Python Core (`src/webapp_starter/`)**:
  - `paths.py`: Upward `pyproject.toml` root discovery with zero hardcoded user paths.
  - `mmx.py`: Optional MiniMax `mmx 1.0.31+` multimodal client pinned to `MiniMax-M4`, `MiniMax-H3-Image`, `MiniMax-H3`, `speech-2.8-hd` (+ direct `t2a_v2` HTTPS helper), `asr-1.0`, `MiniMax-VLM`, and `music-3.0` policy blocking `<= music-2.6`.
  - `bundler.py`: Single-file autonomous offline HTML bundler (`dist/<slug>-standalone.html`) asserting zero external CDN/font dependencies.
  - `cli.py`: `doctor [--require-mmx]`, `models`, `build`, and `serve` (strict `127.0.0.1` binding).
- **Zero-Build Mobile, Tablet & Desktop 3-Pane Web App (`site/`)**:
  - Responsive layout spanning Mobile (`< 768px` bottom dock + safe areas), Tablet (`768–1023px`), and Desktop 3-Pane (`>= 1024px / 1200px+` collapsible left rail + main workspace + docked live inspector).
  - 3 curated zero-FOUC themes (`midnight-gold`, `daylight-slate`, `tokyo-night`), keyboard shortcuts (`1`/`2`/`3`, `T`, `[`, `?`, `Esc`), Chrome Reading Mode meta tags, `prefers-reduced-motion`, `prefers-contrast: more`, `@media print`, and opt-in MiniMax sandbox (`data-mmx-enabled`).
- **Automation, QA & Global Harness Tooling (`tools/`)**:
  - `bootstrap.py` (`--name`, `--slug`, `--without-mmx`, `--render-banner`, `--dry-run`).
  - `render_branding.py` + `branding.json` generating signature `1120×360 @ 2x` `docs/header-banner.png`.
  - `qa_capture.py` capturing 6 deterministic multi-viewport screenshots with 0 console error, 0px overflow & `>= 44×44 px` tap target assertions.
  - `security_audit.py` scanning for API keys, private keys, DB credentials & hardcoded personal profile paths.
  - `install_harness_rules.py` non-destructively installing global standards across Antigravity/Gemini, Claude Code, Codex, OpenCode, and Kilo Code.
- **Harness- & LLM-Agnostic Governance & Automated Verification**:
  - Canonical `AGENTS.md`, `docs/STRUCTURE-POLICY.md`, `docs/HARNESS-RULES.md`, `docs/TECHNICAL.md`, `docs/USER_MANUAL.md`, `SECURITY.md`, thin pointers (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`), and 5 byte-synced skills in both `.agents/skills/` and `.github/skills/`.
  - Complete `pytest` unit, repo-tidiness hygiene, skill-parity, bootstrap, and Playwright multi-viewport E2E suite plus GitHub Actions CI.
