<!-- project-intro:start -->
<p align="center"><img src="04.%20Documentation/header-banner.png" alt="WebApp Boilerplate with a Rust workspace and local browser preview" width="100%"></p>

# WebApp Boilerplate

Create a responsive web app with Rust, HTML and CSS. Compile browser interactions to WebAssembly, keep assets local and deliver a single offline file, an installable site or a native server. The studio shows one possible layout.
<!-- project-intro:end -->

<a href="https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate/releases/tag/v1.1.11"><img src="https://img.shields.io/badge/release-v1.1.11-f0c53c?style=for-the-badge" alt="Release v1.1.11"></a>

Current release **[`v1.1.11`](https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate/releases/tag/v1.1.11)** · [Release notes](CHANGELOG.md) · [User manual](04.%20Documentation/USER_MANUAL.md) · [Upgrade guide](04.%20Documentation/BOILERPLATE-UPGRADES.md)

## Run locally

Install stable Rust with Cargo and a native linker. Use Chrome, Edge or Chromium for browser checks and artwork. Run these commands from the repository root.

```sh
rustup target add wasm32-unknown-unknown
cargo run --locked -- doctor --strict
cargo run --locked -- dev
```

Open [the local preview](http://127.0.0.1:8765/). Refresh after editing the site or browser code. Restart the command after changing native Rust or configuration. A browser can open the exported HTML without the Rust toolchain.

<!-- template-onboarding:start -->
## Create an application

```sh
cargo run --locked -- bootstrap --name "Field Notes" --slug field-notes --dest ../field-notes --without-mmx --dry-run
```

Review the destination and repeat without `--dry-run`. Set `--github-user` to your own account. The optional MiniMax client requires a separate installation only when used. Verify the generated project from its own directory.
<!-- template-onboarding:end -->

## Choose your delivery format

| Goal | Command | Result |
| --- | --- | --- |
| Share one file | `cargo run --locked -- build` | Open `dist/webapp-starter-standalone.html` offline. |
| Install in a browser | `cargo run --locked -- build --format pwa` | Deploy the contents of `dist/pwa/` together on HTTPS. |
| Serve local assets | `cargo run --release --locked -- build --format native` | Run the executable in `dist/` and open its loopback URL. |

Edit [webapp.toml](webapp.toml) to select pages, paths and formats. Remove the `wasm` and `bridge` entries for static HTML and CSS. A one-column reading app can omit `layout = "studio"`. Keep common accessibility checks for every layout.

## Verify the app

```sh
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
cargo run --locked -- qa --capture
cargo run --locked -- audit
cargo run --locked --bin security -- --offline --fail-on high
```

[Verification matrix](03.%20Testing/TESTING.md) · [Technical design](04.%20Documentation/TECHNICAL.md) · [Nine local skills](04.%20Documentation/SKILLS.md) · [Security policy](SECURITY.md)

## Built with This Boilerplate

<!-- siblings:start -->
Public repositories built with or adopted into this boilerplate (registry: [`04. Documentation/PROJECTS.md`](04.%20Documentation/PROJECTS.md); private repositories are listed only with the owner's opt-in):

<table>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/pocket-fables">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/pocket-fables/main/04.%20Documentation/header-banner.png" alt="Pocket Fables banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/pocket-fables">Pocket Fables</a></strong> — <code>boilerplate v1.0.1</code> · <a href="https://legendarylionman.github.io/pocket-fables/">live demo</a></p>
      <p>Offline-capable multilingual children's storybook studio (PT-PT, EN, DE) with MiniMax illustrations, per-page narration, music and video, built into single-file HTML books.</p>
    </td>
  </tr>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/ia-leiloes">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/ia-leiloes/main/04.%20Documentation/header-banner.png" alt="IA Leilões banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/ia-leiloes">IA Leilões</a></strong> — <code>boilerplate v1.0.1</code> · <a href="https://legendarylionman.github.io/ia-leiloes/">live demo</a></p>
      <p>Portuguese real-estate auction dashboard with a map by municipality, search and filters, and a comparison with residential sale prices per m² (Leaflet + SQLite).</p>
    </td>
  </tr>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/grundkenntnistest-zurich">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/grundkenntnistest-zurich/main/04.%20Documentation/header-banner.png" alt="Grundkenntnistest Zürich banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/grundkenntnistest-zurich">Grundkenntnistest Zürich</a></strong> — <code>adopted</code> (reference, no lineage yet) · <a href="https://legendarylionman.github.io/grundkenntnistest-zurich/">live demo</a></p>
      <p>Print-ready card game with all 350 questions of the Zurich naturalisation knowledge test, plus an installable offline quiz app (GitHub Pages and a single HTML file).</p>
    </td>
  </tr>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/sonic-sounds">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/sonic-sounds/master/docs/header-banner.png" alt="Sonic Sounds banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/sonic-sounds">Sonic Sounds</a></strong> — <code>adopted</code> (reference, no lineage yet)</p>
      <p>Local-first music-album design and production studio: 3-pane workspace, persistent cassette header player, 6 themes and a MiniMax mmx pipeline (Quart + SQLite + plain JS).</p>
    </td>
  </tr>
</table>
<!-- siblings:end -->

---

## Example interface

![Studio showing the navigation rail, workspace and inspector](qa_screenshots/05_desktop_3pane.png)

[Mobile](qa_screenshots/01_mobile_dark.png) · [Tablet](qa_screenshots/03_tablet_portrait.png) · [MIT license](LICENSE)
