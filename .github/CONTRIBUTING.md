# Contributing to WebApp Starter

Thanks for contributing! This repository is designed to stay clean across humans, cloud sessions, and multiple AI coding harnesses.

## Local Setup

Install Rust using [rustup](https://rustup.rs/) and have a Chromium-family browser available. The QA runner detects Chrome, Chromium, and Edge. Set `CHROME_BIN` to the browser executable if detection fails.

Local toolchain installation:

```powershell
rustup toolchain install stable --profile minimal --component rustfmt --component clippy
rustup target add wasm32-unknown-unknown --toolchain stable
```

## Mandatory Verification Before Opening a PR

Read-only local checks and automated tests:

```powershell
cargo run --locked -- status
cargo run --locked -- doctor --strict
cargo run --locked -- audit
cargo test --locked
cargo run --locked --bin security -- --offline --fail-on high
cargo run --locked --bin deps-check -- --offline --markdown
cargo run --locked -- upgrade registry --check
```

Local build and QA generators:

```powershell
cargo run --locked -- build
cargo run --locked -- qa --capture
```

If the UI or branding changed, visually inspect `qa_screenshots/*.png` and `04. Documentation/header-banner.png`.

If you update `tools/siblings.json`, regenerate the registry with `cargo run --locked -- upgrade registry --write`.

A fix that every sibling project needs belongs here first. See the `boilerplate-contribute` skill and the *Boilerplate Learning Proposal* issue template.

## Standards

- Follow [`AGENTS.md`](../AGENTS.md) and [`04. Documentation/STRUCTURE-POLICY.md`](../04.%20Documentation/STRUCTURE-POLICY.md).
- Keep `.agents/skills/` and `.github/skills/` byte-for-byte identical.
- Keep the project root tidy and prevent secret or personal path leakage.
- Update `README.md`, `CHANGELOG.md`, `04. Documentation/`, and matching skills in the same commit cycle.
- Describe changes under `CHANGELOG.md`'s `[Unreleased]` section. The release workflow manages versions and tags.
