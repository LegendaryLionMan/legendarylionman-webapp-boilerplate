---
name: webapp-bootstrap
description: >-
  Initialize a new Rust and WebAssembly application from the LegendaryLionMan
  WebApp Boilerplate, configure its branding and outputs, and optionally install
  shared engineering rules into agent harnesses.
---

# Bootstrap and rebranding

## 1. Prepare and validate the source

Install the stable Rust toolchain, the WebAssembly target, Git, and Chrome or Chromium. Set CHROME_BIN to the browser executable if discovery fails.

```powershell
rustup toolchain install stable --profile minimal --component rustfmt --component clippy
rustup target add wasm32-unknown-unknown
cargo run --locked -- status
cargo run --locked -- doctor --strict
```

Use a clean source release checkout for verifiable lineage. An archive or template copy without upstream Git evidence may be marked unverified.

## 2. Generate a project

Preview the changes first. Select a new destination outside the template (or directly under its existing .tmp directory). The parent must exist and the destination must be absent.

```powershell
cargo run --locked -- bootstrap --name "My Studio" --slug my-studio --dest ../my-studio --description "Cross-device studio" --without-mmx --dry-run
```

The following command creates and initializes that project. Without --dest, bootstrap initializes the current template checkout in place, so use a separate copy for that mode.

```powershell
cargo run --locked -- bootstrap --name "My Studio" --slug my-studio --dest ../my-studio --description "Cross-device studio" --without-mmx --render-banner
```

- Bootstrap is a one-time initializer. It validates metadata, excludes build artifacts and credentials, rejects unsafe symlinks, stages the separate destination, and records the source version and revision in project-status.json.
- Choose --without-mmx for a non-AI app. Choose --with-mmx for an AI app. The former hides AI UI while leaving the optional client available.
- Inspect the reported origin and lineage before publishing. The generator initializes local Git in a new destination and sets the origin. Remote publication is a separate action.
- When lineage is unverified, use the boilerplate-upgrade skill to verify the baseline before applying updates.

## 3. Branding and harness rules

Edit tools/branding.json for the title, eyebrow, subtitle, description, pills, version, device badge and status text. The branding command writes the transparent 2240×720 banner and the 192, 512, maskable 512 and Apple 180 pixel app icons.

```powershell
cargo run --locked -- branding
```

Inspect the images at full size for balanced typography, clipping, transparent corners and the maskable icon's safe zone. Increment VERSION in site/sw.js after changing the deployed shell or icons.

The following harness preview and check are read-only. Running without flags writes managed blocks to home-directory harness configuration files while preserving other text. Review the intended targets before installing. Use --home to test against a separate directory and --include-hermes to opt into Hermes.

```powershell
cargo run --locked -- harness --dry-run
cargo run --locked -- harness --check
```

## 4. Verify the generated project

Run from the generated project root, including scratch projects.

```powershell
cargo run --locked -- status
cargo run --locked -- doctor --strict
cargo run --locked -- build --format all
cargo test --locked
cargo run --locked -- audit
cargo run --locked -- qa --capture
```

Read and update the requirements, planning and current lifecycle stage evidence. Confirm responsive views, offline behavior and security checks in both the template and representative generated applications.
