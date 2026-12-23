# Repository structure

Stages 00–05 contain requirements, planning, implementation notes, verification, documentation and release instructions. Keep each decision in its owning document and update project-status.json when focus changes.

| Location | Ownership |
| --- | --- |
| Cargo.toml, Cargo.lock, webapp.toml | Rust package, dependency resolution and public site configuration |
| src/ and src/bin/ | Shared native code, command dispatch, QA, security and release binaries |
| web/ | Rust sources compiled for the browser |
| site/ | Public HTML, CSS, browser bindings, manifest and local assets |
| tools/ | JSON policies, registry and branding data |
| tests/ | Rust integration tests |
| .agents/skills/ and .github/skills/ | Identical local skills |
| qa_screenshots/ | Reviewed reference captures |
| dist/, target/, .tmp/ | Ignored outputs and scratch work |

Keep private inputs outside site/. Do not commit generated binaries, credentials, temporary scripts, audit dumps or duplicate planning files. See [agent instructions](../AGENTS.md).
