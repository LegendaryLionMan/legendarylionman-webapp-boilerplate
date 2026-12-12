# Projects Built with This Boilerplate

Registry of **public** repositories derived from or adopted into `LegendaryLionMan/legendarylionman-webapp-boilerplate`.

> **Privacy policy**: Only **public** repositories are listed. Private repositories are excluded by default and added only with the owner's explicit opt-in.

The table below and the README showcase are rendered from [`tools/siblings.json`](../tools/siblings.json). Edit that file, then run `python tools/boilerplate_upgrade.py registry --write`; `tests/test_boilerplate_upgrade.py` fails when the rendered sections drift from it. For live versions, CI and repository settings run `python tools/boilerplate_upgrade.py fleet --markdown`; the latest review is in [`01. Planning/PROJECT-REVIEW.md`](../01.%20Planning/PROJECT-REVIEW.md). The closing **Related repos** section of every sibling README is rendered from the same registry with `python tools/boilerplate_upgrade.py related --repo OWNER/NAME --dir <checkout> --write`.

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
| `derived` | Created with **Use this template** + `tools/bootstrap.py`; records a `boilerplate` lineage block and can run `upgrade`. |
| `adopted` | Predates the boilerplate or follows its structure without lineage; listed as a reference implementation until it records a baseline with `adopt`. |

---

## Registering a New or Adopted Project

1. **New projects**: `tools/bootstrap.py` records the `boilerplate` lineage (repo, version, commit, date) in `project-status.json` automatically.
2. **Existing projects**: run `python tools/boilerplate_upgrade.py adopt --version <X.Y.Z>` inside the project to record a baseline before using `upgrade --check` / `--plan` / `--apply`.
3. **Adding to this registry**: add an entry to `tools/siblings.json` (`repo`, `title`, `relation`, `created_from`, `branch`, `banner`, `homepage`, `summary`), run `registry --write`, render the new sibling's `Related repos` section with `related --repo <OWNER/NAME> --dir <checkout> --write`, and open a PR. `fleet --discover` lists public repositories that record this boilerplate but are not registered yet.
