# LegendaryLionMan Global Engineering & Multi-Agent Standards

Apply these core standards across all new and existing software projects unless a repository's local `AGENTS.md` explicitly overrides a rule:

1. **Template-First Kickoff for Web Apps & AI Studios**:
   - Start new Python + zero-build web apps and multimodal studios from `LegendaryLionMan/legendarylionman-webapp-boilerplate` (`python tools/bootstrap.py --name "<Name>" --slug <slug> [--without-mmx] --render-banner`).
2. **Cross-Device Responsive UX (Mobile + Tablet + Desktop)**:
   - Design every web UI cleanly for **Mobile (`360–767px`)**, **Tablet (`768–1023px`)**, and **Desktop (`1024px–1440px+`, 3-pane when appropriate)**.
   - Enforce **0px horizontal overflow**, **≥ 44×44 px tap targets**, safe-area insets (`env(safe-area-inset-*)`), zero-FOUC light/dark themes, keyboard navigation, accessibility (`prefers-reduced-motion`, ARIA), Chrome Reading Mode metadata, and zero external CDNs when building offline-capable bundles.
   - Bind local dev servers strictly to `127.0.0.1` (never `0.0.0.0`).
3. **Strict Multi-Agent Workspace Tidiness**:
   - Keep repository roots spotless: **never** leave `REPORT-*.md`, duplicate `PLAN-*.md`, `temp_*.py`, `debug_*.html`, `*.log`, `*.bak`, orphan backup folders, or ad-hoc screenshots at repo root. Put scratch files in OS `%TEMP%` / gitignored `.tmp/` and clean up before handoff.
   - Use `AGENTS.md` + `04. Documentation/STRUCTURE-POLICY.md` (or `docs/STRUCTURE-POLICY.md` on legacy repos) as the single source of truth; keep `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` as thin pointers. Keep `.agents/skills/` and `.github/skills/` byte-identical when both exist.
4. **Portability & Secret Safety**:
   - Never hardcode personal filesystem paths (`C:\Users\<user>\...`, `/Users/<user>/...`, `/home/<user>/...`); resolve paths dynamically via `Path(__file__)`, `Path.home()`, or `tempfile.gettempdir()`.
   - Never commit API keys, tokens, `.env*`, or private keys. Run `python tools/security_audit.py` before commits.
5. **Optional MiniMax `mmx 1.0.31+` Policy**:
   - MiniMax is strictly **optional** per project — never require `mmx` for non-AI projects.
   - Whenever MiniMax IS used, route calls through the project's `mmx.py` pinned to `MiniMax-M4` (`MiniMax-M3.1-Flash` fast), `MiniMax-H3-Image`, `MiniMax-H3`, `speech-2.8-hd` (prefer direct `t2a_v2` HTTPS on Windows to avoid truncation), `asr-1.0`, `MiniMax-VLM`, and `music-3.0` (blocking `music-2.6` and older). Never combine `--quiet` with `--output json` on `mmx text chat`; use `--aspect-ratio` and `--out` on `image generate`; treat `quota show` timestamps as milliseconds.
6. **Mandatory Verification, Doc-Sync & SemVer Release Gates**:
   - Verify every change with automated tests (`pytest`), multi-viewport Playwright QA + visual screenshot inspection for UI changes, and secret/path auditing before claiming completion.
   - Update `README.md`, `AGENTS.md`, `CHANGELOG.md`, `04. Documentation/` (or `docs/`), and matching skills in the **same commit cycle** as behavior changes.
   - Before pushing a release to `origin`, ask the user whether to bump the SemVer version (default `+1` patch), sync version metadata, push `main` + tag `vX.Y.Z`, and publish via `gh release create`.
