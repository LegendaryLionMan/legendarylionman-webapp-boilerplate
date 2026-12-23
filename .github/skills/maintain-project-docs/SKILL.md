---
name: maintain-project-docs
description: >-
  Keep lifecycle evidence, architecture, CLI documentation, skills, visuals and
  automated release records synchronized with every implementation change.
---

# Documentation sync and handoff

Apply this skill on changes to Rust, UI, automation, CLI flags, requirements or release policy.

| Change | Update in the same commit cycle |
| --- | --- |
| Runtime or build | README.md, AGENTS.md, technical and user manuals, implementation map and corresponding Rust skill |
| UI or accessibility | README preview captions, user manual, visual guidance, UX and QA skills, reviewed QA captures |
| Optional mmx, generator, security or workflows | README, AGENTS.md, technical/manual documentation, respective skills |
| Any shipped change | CHANGELOG.md [Unreleased]; matching requirement/plan/testing evidence where relevant |
| Skill edit | Keep .agents/skills and .github/skills byte-identical |

Follow 04. Documentation/WRITING-GUIDE.md, VISUAL-GUIDE.md, GLOSSARY.md and STRUCTURE-POLICY.md. Check relative links against the project root, including in generated projects. Pair diagrams and screenshots with meaningful text, use descriptive alt text and place the risk or effect of a mutating command before the command. Distinguish read-only inspections, filesystem generators, loopback serving and remote operations.

## Verification and tidy handoff

```powershell
cargo run --locked -- status
cargo run --locked -- audit
cargo test --locked
cargo run --locked -- build
cargo run --locked -- qa --capture
```

Review changed images visually. Remove scratch files created for the task, keep root files within the documented structure, and check git status for only intentional changes. Keep CLAUDE.md, GEMINI.md and .github/copilot-instructions.md as thin pointers to AGENTS.md. Record the current stage and evidence in project-status.json and the corresponding 00–05 documents. Use the complete verification loop from webapp-qa-validation before handoff.

## Release on merge

Every normal PR merged to the default branch triggers a release. Fewer than five merged PRs since the last tag yields a patch, five or more yields a minor. Major releases require the owner's approval and manual workflow dispatch with bump major. The template's initial Rust migration intentionally waits for that owner-approved major release.

Keep all version fields unchanged in ordinary PRs. Add changes to [Unreleased], including Upgrade notes for derived projects when needed. The auto-release workflow invokes the Rust release binary using tools/release.json, creates and merges a release PR after required checks, tags its merge commit and starts publication. Check workflow results and pull the released default branch before beginning further upgrades.
