# Sibling project review

Snapshot of the four public repositories in [`tools/siblings.json`](../tools/siblings.json), taken on 2026-12-12 from their default branches on GitHub (`python tools/boilerplate_upgrade.py fleet --markdown`, repository settings, latest releases, READMEs and CI runs). Boilerplate latest release at the time: `v1.0.1`. Re-run `fleet` for the live state.

## Fleet status

| Sibling | Relation | App release | Boilerplate lineage | Stack | Last CI on default branch | Protected | Pages | Open PRs |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| [Pocket Fables](https://github.com/LegendaryLionMan/pocket-fables) | derived | `v1.1.0` (stage `05`) | `v1.0.1` @ `41748f3`, standard block (`v` prefix) | Python package `pocket_fables`, single-file HTML builder, MiniMax `mmx` | CI: success | No | Yes | 1 (`feat/installable-pwa`: PWA + automatic releases) |
| [IA Leilões](https://github.com/LegendaryLionMan/ia-leiloes) | derived | `v0.1.0` (stage `02`) | `v1.0.1` @ `41748f3` in a **list** with Portuguese keys, plus StopWatch boilerplate `v1.7.0` | Python package `ia_leiloes`, SQLite, Leaflet, zero-build UI | Verificar projeto: success | Yes (`merge-ready`) | Yes | 0 |
| [Grundkenntnistest Zürich](https://github.com/LegendaryLionMan/grundkenntnistest-zurich) | adopted | `v1.2.0` (stage `05. Go-Live`) | none (`project-status.json` uses its own schema: `project`, `state`, `open`) | Plain HTML/CSS/JS, Node `.mjs` tools, PyMuPDF/Pillow checks | CI: success | No | Yes | 0 |
| [Sonic Sounds](https://github.com/LegendaryLionMan/sonic-sounds) | adopted | `v0.4.0` | none (no `project-status.json`; `docs/` layout) | Quart + SQLite + plain JS, MiniMax `mmx` | **tests: failure** | No (default branch `master`) | No | 0 |

## Active functionality

| Sibling | What the app does today |
| :--- | :--- |
| Pocket Fables | Multilingual (PT-PT, EN, DE) children's storybook studio. Flagship story with 10 illustrations, 30 narration MP3s, music and a video montage, built into a ~44 MB single-file HTML book and a story shelf. CLI: `status`, `doctor`, `models`, `audit` (PT-BR drift / CJK leak check), `build`, `build-all`, `narrate` (direct `t2a_v2`). Live on GitHub Pages; the open PR adds an installable PWA and automatic releases. |
| IA Leilões | Dashboard of Portuguese real-estate auctions: filters and saved searches, table with indicators, municipality atlas (Leaflet), per-row analysis against residential sale prices per m², local SQLite data with recovery. Pages demo, release and verify workflows, Dependabot, and the StopWatch `boilerplate-upgrade` / `boilerplate-contribute` skills already copied in. |
| Grundkenntnistest Zürich | Print-ready card game with all 350 questions of the Zurich naturalisation test (verified against the official catalogue), print layout controls and PDF checks, plus a quiz app: official 50-question mode, sequential/random rounds, results by section. Installable PWA on Pages and an offline single-file download. |
| Sonic Sounds | Local-first music-album design and production studio: 3-pane workspace, 12-layer pipeline, Maren Sol 12-folder vault, cassette library with HTTP range streaming, persistent header player with 15 shortcuts, 6 themes, MiniMax `mmx` pipeline (lyrics, covers, video, voice, ASR, music). Predates the boilerplate (its `mmx.py` and security audit are earlier copies of the boilerplate's). |

## Common fixes and where they apply

| Fix or enhancement (boilerplate) | Pocket Fables | IA Leilões | Grundkenntnistest | Sonic Sounds |
| :--- | :--- | :--- | :--- | :--- |
| `security_audit.py` misses escaped `C:\\Users\\<name>` paths | **Affected** (same pattern, verified) | **Affected** (verified) | n/a (no scanner) | Different scanner, check by hand |
| `mmx.extract_output_path` drops the drive letter; failed calls report a stale file | **Affected** (identical code) | n/a (no `mmx`) | n/a | **Affected** (identical code) |
| `license = { text = "MIT" }` deprecated (setuptools rejects it from 2027-02-18) | **Affected** | Already `license = "MIT"` | n/a (no `pyproject.toml`) | **Affected** |
| Installable PWA (`v1.0.1` → unreleased) | In progress (open PR) | Not yet | Has its own | n/a (local server app) |
| Standard lineage block | OK (`adopt` drops the `v` prefix) | Run `adopt --version 1.0.1` (keeps the StopWatch entry) | Run `adopt` if it should track upgrades | Needs `project-status.json` first |
| CI on Windows + browser E2E job | Worth adopting (`ci.yml` is a merge file) | Has its own verify workflow | Has its own | Failing on Linux: `tests/test_singleton.py` passes `creationflags` (Windows-only) |
| Branch protection on the default branch | Missing | Present | Missing | Missing |
| Service worker owns only its own caches (B01): every Pages site of the owner shares the origin `legendarylionman.github.io` | Partly: cleanup is already scoped (`key.startsWith('pocket-fables-')`), but reads use the global `caches.match` and runtime writes are not awaited. Port the scoped reads and `event.waitUntil` | n/a (no service worker) | Fixed on 2026-12-12 in [`b4595e5`](https://github.com/LegendaryLionMan/grundkenntnistest-zurich/commit/b4595e5): `play/sw.js` now deletes and searches only caches named `grundkenntnistest-zurich-*`. Before, it deleted **every** other cache on activation, so opening the quiz emptied Pocket Fables' offline copy | n/a (local server app) |
| Offline bundle subset (B08) and `doctor --strict` (B10) | `bundler.py` is a merge file: compare with its own HTML builder | n/a | Own Node tools | n/a |

## Findings for the StopWatch boilerplate

- **Tag clash in `upgrade`** — `tools/boilerplate_upgrade.py` there runs `git fetch boilerplate --tags`. In a sibling that has its own tag with the same name as a boilerplate tag (for example its own `v1.0.0`), Git refuses to clobber it and the fetch exits `1`, so `upgrade --check/--plan/--apply` aborts. Reproduced with two local repositories on 2026-12-12. This boilerplate fetches into `refs/boilerplate/tags/*` instead; worth porting back.
- **Lineage shapes** — IA Leilões records both boilerplates in one list with Portuguese keys; the StopWatch reader only accepts a single English `boilerplate` object. The tolerant reader here (`read_lineage`) is a candidate for the shared contract.

## Next steps

1. Release this boilerplate (lineage tooling, fixes, CI) and run `fleet` again: the two derived siblings will then show `update-available`.
2. In Pocket Fables and IA Leilões: `adopt --version 1.0.1` (normalizes the block), then `upgrade --apply` on a branch, and the `pyproject.toml` / PWA steps from the upgrade notes by hand.
3. Sonic Sounds: fix the Linux-only test failure on `master`; consider `project-status.json` + `adopt` to join the upgrade flow.
4. Grundkenntnistest Zürich: decide whether it should track boilerplate upgrades (`adopt`) or stay a structure-only reference.
5. Enable branch protection (required CI check) on the siblings that lack it.
