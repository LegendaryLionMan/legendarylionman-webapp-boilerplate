---
name: webapp-rust-wasm
description: >-
  Develop Rust CLI and WebAssembly application logic, maintain the browser ABI,
  build standalone HTML, installable PWA and native loopback distributions, and
  diagnose errors with Cargo and Chromium.
---

# Rust and WebAssembly development

## 1. Architecture

- src/ implements the Rust host CLI, build, serving, lifecycle automation and optional mmx integration.
- web/app.rs is the application controller compiled to wasm32-unknown-unknown. Implement view state, themes, diagnostics, checklist and MiniMax command presentation in Rust.
- site/index.html and site/styles.css provide accessible semantic markup and responsive styling. site/app.js is a small host binding containing the WebAssembly loader and browser primitives. site/sw.js supplies the service-worker browser APIs.
- webapp.toml declares the site, page list, WebAssembly source, browser bridge, layout and enabled formats. Keep paths relative and validate every declared asset before packaging.

## 2. Work with the application

```powershell
rustup target add wasm32-unknown-unknown
cargo run --locked -- doctor --strict
cargo fmt --all -- --check
rustfmt --edition 2024 --check web/app.rs
cargo clippy --locked --all-targets
cargo test --locked
cargo run --locked -- build --format all
```

Use the loopback server for interactive development. It must bind only to 127.0.0.1. Open the reported local address in Chromium.

```powershell
cargo run --locked -- dev --port 8765
```

Build all formats for release verification. The HTML artifact must open from a local file with no HTTP requests. The PWA output must include the manifest, service worker, icons and compiled WebAssembly. A native executable packages the same assets and starts a loopback-only server. Use the actual dist paths printed by the CLI.

## 3. Maintain the browser ABI

The Rust module imports the browser namespace and exports memory, start and dispatch. DOM handles are opaque and browser-owned. UTF-8 data crosses the boundary using pointer and length pairs into WebAssembly memory. Keep JS limited to DOM, storage, timers, events, clipboard, downloads and browser loader operations. Compile application behavior into Rust. Maintain the single __WEBAPP_WASM_BASE64__ substitution marker in the source bridge and ensure builds replace it.

- Rust owns application state and UI decisions. Preserve focus, overlay state and persisted data when extending handlers.
- Browser callbacks dispatch to Rust. Avoid reentrant mutable state borrows and defer asynchronous results until synchronous dispatch returns.
- Keep the initial theme bootstrap synchronous before paint. Test storage-disabled, non-AI, offline and file-origin behavior.
- Keep PWA registrations and manifest references in the PWA-BEGIN/PWA-END regions so standalone packaging removes them.

## 4. Rust implementation quality

Use Result and meaningful error context for filesystem, subprocess, network and parsing failures. Prefer typed configuration structures, Path and PathBuf, borrowed values and explicit ownership. Use unwrap only when an invariant is already established or in tests. Avoid global mutable state, unsafe memory access outside the defined browser ABI, unchecked external input, shell interpolation and hardcoded personal locations.

Use Command with individual arguments, tempfile-owned paths, checked exit status and bounded network operations. Validate output destinations and relative asset paths against their intended roots. Make file updates recoverable if writes fail midway. Keep tests focused on reproducible behavior and run the security gate and browser QA before handoff.
