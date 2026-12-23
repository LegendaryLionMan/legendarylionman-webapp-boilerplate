# Module map

| Path | Responsibility |
| --- | --- |
| `src/main.rs` | CLI, status, diagnostics, project checks and delivery selection |
| `src/web.rs`, `src/wasm.rs` | Resolve assets, compile the browser module, package HTML and native content |
| `src/server.rs` | Loopback preview and embedded application server |
| `web/app.rs`, `site/app.js` | Studio logic in Rust and browser API bindings |
| `site/index.html`, `site/styles.css` | Semantic markup and responsive layout |
| `site/sw.js`, `site/manifest.webmanifest` | Optional installation and caching |
| `src/generator.rs` | Project creation, updates, registry and harness instructions |
| `src/mmx.rs` | Optional MiniMax integration |
| `src/browser.rs`, `src/qa.rs`, `src/branding.rs` | Chromium protocol, acceptance checks, captures and artwork |
| `src/bin/` | Release automation, security gate and dependency reporting |
