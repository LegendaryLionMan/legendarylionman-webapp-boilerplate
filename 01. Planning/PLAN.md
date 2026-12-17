# Plan and decisions

## Template milestones

| Milestone | Result |
| :--- | :--- |
| **Foundation (`v1.0.0`)** | Deliver portable Python core (`paths.py`, `bundler.py`, `cli.py`, optional `mmx.py`), zero-build Mobile/Tablet/Desktop 3-Pane `site/`, Playwright QA captures, security audit, bootstrapper, global harness rules sync, and GitHub CI. |
| **Lifecycle workflow (`00`–`05`)** | Adopt hybrid `00. Requirements` through `05. Go-Live` lifecycle folders plus `project-status.json` and `cli status`, while keeping standard space-free Python/web roots (`src/`, `site/`, `tests/`, `tools/`). |
| **Siblings & upgrades (`v1.1.0`)** | Share the lineage/upgrade contract of the M5Stack StopWatch Boilerplate: lineage at bootstrap, `upgrade --check/--plan/--apply`, the public sibling registry and a weekly fleet check, so a fix made here reaches every sibling. Review in [`PROJECT-REVIEW.md`](PROJECT-REVIEW.md). |
| **Pilot & extend** | Instantiate real web apps and AI studios from this template; track friction points in [`IDEAS.md`](IDEAS.md) and promote recurring patterns only after proven reuse. |

For a new app, replace the milestones above with small vertical slices that each map to requirement IDs in [`00. Requirements/REQUIREMENTS.md`](../00.%20Requirements/REQUIREMENTS.md), and keep the active stage and focus current in [`project-status.json`](../project-status.json).

## Architecture decisions

| Decision | Rationale and revisit condition |
| :--- | :--- |
| **Hybrid root layout (`00–05` lifecycle + space-free `src/`, `site/`, `tests/`, `tools/`)** | Preserves intuitive stage navigation (`00`–`05`) for humans and AI agents while keeping `pyproject.toml`, `pip install -e .`, `pytest`, and shell tooling clean and free of spaces in code/test paths. Revisit only if a project has no Python package root. |
| **Single canonical docs home (`04. Documentation/`)** | Prevents split-brain duplication between `docs/` and `04. Documentation/`. All architecture, manual, structure policy, harness rules, skill inventory, and hero banner assets live together. |
| **Zero-build vanilla frontend + autonomous offline bundler** | Eliminates npm/node bundler churn for lightweight local-first studios and guarantees a single offline HTML artifact in `dist/` with zero CDN calls. Revisit if a derived app genuinely needs a heavy SPA framework. |
| **Strictly optional MiniMax `mmx 1.0.31+` module** | Non-AI apps must test, build, and pass `cli doctor` with exit code `0` without installing `mmx`, while AI studios immediately inherit pinned models and Windows CLI safeguards. |
| **Clean project bootstrap reset (`stage: "00"` & empty bug log)** | `tools/bootstrap.py` resets `project-status.json` and clears template findings below `<!-- project-bug-log -->` in `03. Testing/BUG_REPORT.md` so every new project begins cleanly. |
| **Per-file renamed 3-way merge for upgrades** | Derived projects rename `src/webapp_starter` and its identifiers, so a plain `git apply --3way` of the upstream diff cannot find the files. Renaming base and new upstream versions first and merging each file with `git merge-file` lands fixes in the renamed package. Upstream tags go to `refs/boilerplate/tags/*` so project tags never clash. |
| **Byte-identical `.agents/skills/` and `.github/skills/`** | Keeps Antigravity/Gemini, GitHub Copilot, Codex, OpenCode, and Kilo Code aligned on the exact same workflows, enforced automatically by `tests/test_project_hygiene.py`. |
| **Deterministic doc gate + non-blocking prose advisory (`TPL-007–009`)** | `tools/check_documentation.py` blocks CI only on repeatable failures (broken local links/anchors, missing image/SVG/Mermaid text equivalents, external assets in offline HTML), while `--advisory` surfaces soft readability hints without false-positive CI failures. Domain-specific project terms live in project-owned `04. Documentation/GLOSSARY-LOCAL.md` alongside boilerplate-managed `GLOSSARY.md`. Revisit if stricter doc linters become zero-false-positive across derived apps. |

## Stage handoffs

- **`00` Requirements → `01` Planning**: Core user flow, acceptance criteria, and non-goals are written with stable requirement IDs.
- **`01` Planning → `02` Implementation**: First vertical slice, key risks, optional modules, and test approach are chosen and recorded.
- **`02` Implementation → `03` Testing**: Code builds cleanly (`cli build`), `cli doctor` passes, and reviewers can reproduce the slice locally.
- **`03` Testing → `04` Documentation**: `pytest`, `qa_capture.py`, `security_audit.py`, and any open defects are logged in [`03. Testing/TESTING.md`](../03.%20Testing/TESTING.md) and [`03. Testing/BUG_REPORT.md`](../03.%20Testing/BUG_REPORT.md).
- **`04` Documentation → `05` Go-Live**: `README.md`, `AGENTS.md`, `04. Documentation/*`, `CHANGELOG.md`, and mirrored skills match the verified implementation.
- **`05` Go-Live → Next cycle**: Version bump, tag `vX.Y.Z`, and GitHub Release (or local-only release decision) are recorded in [`05. Go-Live/RELEASE.md`](../05.%20Go-Live/RELEASE.md), and `project-status.json` advances to the next focus.
