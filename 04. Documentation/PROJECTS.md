# Projects Built with This Boilerplate

Registry of **public** repositories derived from or adopted into `LegendaryLionMan/legendarylionman-webapp-boilerplate`.

> **Privacy policy**: Only **public** repositories are listed. Private repositories are excluded by default and added only with the owner's explicit opt-in.

The table below and the README showcase are rendered from [`tools/siblings.json`](../tools/siblings.json). Edit that file, then run `cargo run --locked -- upgrade registry --write`. CI checks the rendered sections for drift. Run `cargo run --locked -- fleet --markdown` for current versions, Rust migration status, CI and repository settings. Render a sibling README's closing **Related repos** section with `cargo run --locked -- upgrade related --repo OWNER/NAME --dir <checkout> --write`.

---

## Public Showcase

<!-- siblings-table:start -->
| Project | Repository | Relation | Created From | Live Demo | Banner |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Pocket Fables** | [LegendaryLionMan/pocket-fables](https://github.com/LegendaryLionMan/pocket-fables) | `derived` | `v1.0.1` | [Pages](https://legendarylionman.github.io/pocket-fables/) | ![Pocket Fables banner](https://raw.githubusercontent.com/LegendaryLionMan/pocket-fables/main/04.%20Documentation/header-banner.png) |
| **IA Leilões** | [LegendaryLionMan/ia-leiloes](https://github.com/LegendaryLionMan/ia-leiloes) | `derived` | `v1.0.1` | [Pages](https://legendarylionman.github.io/ia-leiloes/) | ![IA Leilões banner](https://raw.githubusercontent.com/LegendaryLionMan/ia-leiloes/main/04.%20Documentation/header-banner.png) |
| **Grundkenntnistest Zürich** | [LegendaryLionMan/grundkenntnistest-zurich](https://github.com/LegendaryLionMan/grundkenntnistest-zurich) | `adopted` | No lineage yet | [Pages](https://legendarylionman.github.io/grundkenntnistest-zurich/) | ![Grundkenntnistest Zürich banner](https://raw.githubusercontent.com/LegendaryLionMan/grundkenntnistest-zurich/main/04.%20Documentation/header-banner.png) |
| **Sonic Sounds** | [LegendaryLionMan/sonic-sounds](https://github.com/LegendaryLionMan/sonic-sounds) | `adopted` | No lineage yet | — | ![Sonic Sounds banner](https://raw.githubusercontent.com/LegendaryLionMan/sonic-sounds/master/docs/header-banner.png) |
<!-- siblings-table:end -->

| Relation | Meaning |
| :--- | :--- |
| `derived` | Created with the template and `bootstrap`. Records a `boilerplate` lineage block and can run `upgrade`. |
| `adopted` | Predates the boilerplate or follows its structure without lineage; listed as a reference implementation until it records a baseline with `adopt`. |

---

## Registering a New or Adopted Project

1. For a new Rust project, `bootstrap` records the boilerplate repository, version, commit and date in `project-status.json`.
2. For an existing Rust project, run `cargo run --locked -- upgrade adopt --version <X.Y.Z>` inside the project to record a known baseline. Then inspect and apply changes with `upgrade --check`, `--plan` and `--apply`. A project still based on the Python tooling needs a dedicated Rust migration.
3. To add a project to the registry, edit `tools/siblings.json` with its repository, title, relation, original boilerplate version, branch, banner, homepage and summary. Run `cargo run --locked -- upgrade registry --write` and render the sibling's related repositories with `cargo run --locked -- upgrade related --repo <OWNER/NAME> --dir <checkout> --write`. Open a pull request. The command `cargo run --locked -- fleet --discover` lists unregistered public repositories that record this boilerplate.
