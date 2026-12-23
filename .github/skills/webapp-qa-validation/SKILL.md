---
name: webapp-qa-validation
description: >-
  Verify Rust unit and integration tests, Chromium viewport and offline tests,
  generated applications, reproducible screenshots, security gates and live
  responsive interactions before release.
---

# QA and security validation

## 1. Verification loop

Install Rust's wasm32-unknown-unknown target and Chrome/Chromium. Set CHROME_BIN only if discovery fails. Run from the project root.

```powershell
cargo run --locked -- status
cargo run --locked -- doctor --strict
cargo run --locked -- models
cargo run --locked -- build --format all
cargo run --locked -- upgrade registry --check
cargo run --locked -- audit
cargo test --locked
cargo run --locked --bin security -- --profile webapp --offline --fail-on high
cargo run --locked --bin deps-check -- --profile webapp --offline --markdown
cargo run --locked -- qa --capture
```

Investigate failing exit codes, preserve reproducers and keep 03. Testing/TESTING.md and BUG_REPORT.md current. The browser suite uses Chromium DevTools through the Rust browser harness. The --capture flag writes deterministic screenshots. Inspect every changed PNG at full resolution for clipping, overflow, legibility, contrast and balanced panes.

For generator or shared feature changes, bootstrap a fresh sample inside an existing .tmp directory (using --dest .tmp/example, with an absent destination), with and without MiniMax. Run the same audit, build, tests and QA from the generated project root.

## 2. Interactive verification

Start a loopback-only dev server.

```powershell
cargo run --locked -- dev --port 8765
```

Use Chromium at 360×800, 390×844, 768×1024, 1024×768, 1280×800 and 1440×900. Switch all visible views through click and keyboard. Cycle themes, reload to check persistence, tick/reset checklist, toggle desktop rail, operate mobile inspector drawer, and check focus trapping and restoration in the help dialog. Exercise resizing through 1200 px and optional MiniMax modality previews. Confirm 0 page/console errors, 0 horizontal overflow, usable text contrast and 44×44 px targets.

## 3. Distribution checks

Open standalone HTML from the local filesystem with networking disabled and inspect network logs. Check it loads and works with zero HTTP requests. Verify the installable PWA uses a scoped cache, survives offline reload and does not interfere with other apps on the same origin. Test the packaged native executable on loopback. Preserve MiniMax-free behavior in a generated non-AI project.
