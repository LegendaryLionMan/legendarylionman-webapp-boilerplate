# Verification matrix

Run from a clean checkout with stable Rust, the wasm32-unknown-unknown target and a Chromium browser. Set CHROME_BIN if discovery fails.

| Area | Verification |
| --- | --- |
| Source | `cargo fmt --all -- --check`, `cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked` |
| Setup | `cargo run --locked -- status`, `cargo run --locked -- doctor --strict` |
| Distribution | `cargo run --locked -- build --format all`. Run the executable outside the repository. Open the exported HTML in a disconnected browser. |
| Browser | `cargo run --locked -- qa --capture`. Review captures at 360, 390, 768, 1024 and 1440 px, keyboard focus, targets, themes, three-pane studio and offline PWA reload. |
| Project | `cargo run --locked -- audit`, `cargo run --locked -- upgrade registry --check`, `cargo run --locked --bin release -- check-current` |
| Security | `cargo run --locked --bin security -- --offline --fail-on high --validate-sbom`. Check the online gate on the release commit. |
| Generator | Test separate destinations, a source archive without Git, the optional module, conflicts, dry runs and independent upgrades. |
| Artwork | `cargo run --locked -- branding`, then inspect the banner and four icons. |

## Migration evidence

Windows reference run on v1.1.11 in an isolated checkout with its original test environment had 276 passes and one skip. The Rust suite groups scenarios differently. Compare the behavior of commands, generated projects and distributions rather than comparing test counts.

The IA Leilões v0.1.8 baseline and the candidate using the shared compiler both passed 54 Rust tests and seven browser scenarios. A synthetic private listing was present when testing public export in the candidate. Live MiniMax generation is outside the automated suite.

Record defects in [the bug log](BUG_REPORT.md). Keep raw logs and private data outside the repository.
