# Agent Skill Inventory

Reusable workflow skills live identically in `.agents/skills/` (Antigravity/Gemini, Codex, OpenCode) and `.github/skills/` (GitHub Copilot/Kilo Code). The Rust project audit checks byte-for-byte parity. They are self-contained repository guidance for the Rust CLI, WebAssembly frontend and Chromium verification.

| Skill | Canonical path | Reusable scope |
| --- | --- | --- |
| **webapp-bootstrap** | [SKILL.md](../.agents/skills/webapp-bootstrap/SKILL.md) | Generate and rebrand a project with the Rust bootstrap and branding commands, configure lineage and optionally install harness rules. |
| **webapp-rust-wasm** | [SKILL.md](../.agents/skills/webapp-rust-wasm/SKILL.md) | Develop Rust host and WebAssembly logic, maintain the browser ABI, use Cargo, build HTML/PWA/native formats and diagnose runtime errors. |
| **webapp-mobile-tablet-ux** | [SKILL.md](../.agents/skills/webapp-mobile-tablet-ux/SKILL.md) | Maintain mobile, tablet and desktop three-pane layouts, accessibility, themes, shortcuts, PWA and offline HTML. |
| **webapp-mmx-multimodal** | [SKILL.md](../.agents/skills/webapp-mmx-multimodal/SKILL.md) | Invoke the optional Rust MiniMax client with pinned models, quota preflight, safe prompts and Windows speech safeguards. |
| **webapp-qa-validation** | [SKILL.md](../.agents/skills/webapp-qa-validation/SKILL.md) | Run Cargo tests, Chromium-DevTools browser validation, generated-project checks, visual QA and the security loop. |
| **security-and-deps** | [SKILL.md](../.agents/skills/security-and-deps/SKILL.md) | Run the security gate and Cargo dependency checks, review generator and server boundaries, credentials, workflow permissions and waivers. |
| **boilerplate-upgrade** | [SKILL.md](../.agents/skills/boilerplate-upgrade/SKILL.md) | Inspect lineage, plan and apply compatible three-way upgrades, adopt verified baselines and monitor sibling health. |
| **boilerplate-contribute** | [SKILL.md](../.agents/skills/boilerplate-contribute/SKILL.md) | Promote a reproducible shared improvement from a derived application upstream and roll it out through releases. |
| **maintain-project-docs** | [SKILL.md](../.agents/skills/maintain-project-docs/SKILL.md) | Maintain lifecycle evidence, architecture documents, mirrored skill parity, visual guidance and release-on-merge governance. |

Read AGENTS.md before applying a skill. Use the template's current Cargo commands and the lifecycle documents to verify the result in the active project.
