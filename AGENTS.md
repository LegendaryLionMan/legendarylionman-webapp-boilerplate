# WebApp Boilerplate agent instructions

Read [project-status.json](project-status.json), [requirements](00.%20Requirements/REQUIREMENTS.md), the active stage and [structure policy](04.%20Documentation/STRUCTURE-POLICY.md). Start with `cargo run --locked -- status`. For defects, read [the bug log](03.%20Testing/BUG_REPORT.md). Choose the relevant instructions from [the nine local skills](04.%20Documentation/SKILLS.md).

## Engineering rules

- Use Rust for application logic, the CLI, tests, generation, auditing and release tooling. Compile browser logic to WebAssembly. Keep HTML and CSS. Use JavaScript only for browser APIs, early theme selection, loading the module and DOM bindings. Static pages can omit WebAssembly.
- Keep resources local. The standalone HTML must run over `file://` with no network requests. Keep installation metadata and service workers in the PWA only. Serve on `127.0.0.1` with no-store and nosniff headers.
- Match layout to the task. Test phone, tablet and desktop, no horizontal overflow, primary touch targets at least 44 × 44 CSS pixels, keyboard focus, readable contrast, reduced motion and print. The reference studio also exercises its rail, inspector, mobile dock, themes, tab shortcuts and help dialog.
- Keep MiniMax optional. Route calls through [src/mmx.rs](src/mmx.rs). Test with dry runs or a local simulator. Never commit credentials, private data, absolute user paths or generated packages.
- Review paths, conflicts and lineage before any upgrade. Migrate each existing application individually. Preserve custom code and identity until the new version is verified.

## Before handoff

Run `cargo fmt --all -- --check`, `cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked` and the [verification matrix](03.%20Testing/TESTING.md). Inspect captures and branding when they change. Keep scratch work in the system temp directory or ignored `.tmp/`.

Update README, this file, release notes, user and technical guides and both skill trees in the same change. The two skill directories must match byte for byte. Keep the six lifecycle directories and a single canonical copy of each guide. Use the [release checklist](05.%20Go-Live/RELEASE.md). Only release automation changes version fields and tags. Major and minor changes need owner approval.
