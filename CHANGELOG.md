# Changelog

All notable changes to **WebApp Starter** (`legendarylionman-webapp-boilerplate`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [v2.0.0] - 2026-12-23

- Run CodeQL for Rust, JavaScript and Actions through a versioned workflow. Include the documentation checker and portability tests in managed updates.

### Breaking changes

- Replace the previous runtime, CLI, project generator and release tooling with Rust. Use Cargo and the wasm32-unknown-unknown target for browser logic.
- Preview with `cargo run --locked -- dev`. Distribute the built HTML, installable PWA or native executable instead of opening the uncompiled studio source.
- Make the studio layout an example. Check accessibility separately for every layout. Add nine self-contained skills, native browser checks and revision-aware updates.
- Migrate existing applications individually. Read [the migration guide](04.%20Documentation/BOILERPLATE-UPGRADES.md) before upgrading.

### Pull requests
- Migrate the web application starter to Rust and WebAssembly (#37)
- Run CodeQL for Rust, JavaScript and Actions (#38)

## [v1.1.11] - 2026-12-17

### Fixed

- The documentation checker now validates Markdown, diagrams, offline HTML and prose when a parent folder is named `.tmp`, `dist` or another excluded name.
- The root hygiene test accepts the `.git` file Git creates in a linked worktree.

### Upgrade notes for derived projects

- Take the checker and regression test together. Run `python tools/check_documentation.py` from the project root. Review any previously hidden issues. Project-local output stays excluded.

### Pull requests
- Check documentation in nested projects and linked worktrees (#34)

## [v1.1.10] - 2026-12-17

### Fixed
- **Documentation Check on Fresh Checkouts Without `dist/` (`tools/check_documentation.py`, `tests/test_documentation.py`)**: Ignored missing target paths pointing into gitignored generated folders (`dist/`, `.tmp/`) in `check_markdown_links()` so `release.yml` (`Test the tagged commit`) and clean clones pass before `cli build` creates `dist/`.

### Upgrade notes for derived projects
- Automatic via `python tools/boilerplate_upgrade.py upgrade --apply`: updates `tools/check_documentation.py` and `tests/test_documentation.py` cleanly.

### Pull requests
- fix(docs): allow links to gitignored dist output before cli build (#32)

## [v1.1.9] - 2026-12-17

### Added
- **Clear Writing, Accessible Visuals & Automated Doc Checks (`TPL-007–009`)**:
  - Added [`04. Documentation/WRITING-GUIDE.md`](04.%20Documentation/WRITING-GUIDE.md), [`04. Documentation/VISUAL-GUIDE.md`](04.%20Documentation/VISUAL-GUIDE.md), [`04. Documentation/GLOSSARY.md`](04.%20Documentation/GLOSSARY.md), and reserved project-owned `04. Documentation/GLOSSARY-LOCAL.md` in `tools/boilerplate-manifest.json`.
  - Added [`tools/check_documentation.py`](tools/check_documentation.py) and [`tests/test_documentation.py`](tests/test_documentation.py): deterministic blocking checks for broken local links/anchors, missing `<img>` / `<svg>` / Mermaid text equivalents, and external assets in offline `site/*.html`, plus `--advisory` readability hints wired into CI (`verify` and `generated` jobs).
- **Global Harness Standards Rule 8 (`04. Documentation/HARNESS-RULES.md`)**: Promoted universal condition-first writing, warning-before-action placement, separated command safety tiers, accessible visuals with text equivalents, and deterministic vs. advisory documentation checks across harnesses (with zero hardware-specific details).

### Changed
- **Documentation & Diagrams (`README.md`, `04. Documentation/USER_MANUAL.md`, `TECHNICAL.md`, `BOILERPLATE-UPGRADES.md`, `05. Go-Live/RELEASE.md`, `AGENTS.md`, `04. Documentation/STRUCTURE-POLICY.md`, `maintain-project-docs`)**: Separated Read-Only Local Checks, Local Build/Generators, Local Loopback Server (`127.0.0.1`), and Remote/Global commands; placed warnings before live API/harness mutations; and added Mermaid flow diagrams paired with written equivalents.

### Upgrade notes for derived projects
- Automatic via `python tools/boilerplate_upgrade.py upgrade --apply`: installs `tools/check_documentation.py`, `tests/test_documentation.py`, and `04. Documentation/{WRITING-GUIDE,VISUAL-GUIDE,GLOSSARY,HARNESS-RULES,STRUCTURE-POLICY}.md`, syncs `maintain-project-docs` skills, and updates `AGENTS.md`, `.github/workflows/ci.yml`, `05. Go-Live/RELEASE.md`, and `tests/test_project_hygiene.py`.
- Derived project `README.md`, `04. Documentation/USER_MANUAL.md`, `04. Documentation/TECHNICAL.md`, `site/`, and optional `04. Documentation/GLOSSARY-LOCAL.md` remain `project_owned` and untouched. Run `python tools/check_documentation.py` after merging to catch any broken links, missing image `alt` text, or missing diagram text equivalents in project-owned docs.

### Pull requests
- docs: add writing, visual, glossary, and doc-check standards (TPL-007..009) (#30)

## [v1.1.8] - 2026-12-17

### Fixed
- **Auto-release pending detection & lease pushes (`tools/auto_release.py`, `.github/workflows/auto-release.yml`)**: Scan `--first-parent` history via `pending_release_info()` so interrupted releases remain recoverable after newer merges, verify commit authorship and `--force-with-lease` before updating `release/*` branches, scope closed PR cleanup to `isCrossRepository == false`, and replan cleanly on `BEHIND`/`DIRTY`.
- **Release & Security Gate SHA binding (`.github/workflows/release.yml`, `.github/workflows/security-scan.yml`)**: Verify `github.sha` matches the resolved tag commit (rejecting mismatched branch dispatches), pass `commit_sha` out of `security-scan.yml` with `persist-credentials: false`, and require `needs.security-gate.outputs.commit_sha == needs.verify.outputs.sha` before `publish`.
- **CycloneDX 1.5 SBOM provenance & validation (`tools/security_gate.py`)**: Resolve real release/package version (`--release-version` -> `pyproject.toml` -> `tools/branding.json` -> `project-status.json`), record commit SHA and component `scope`/`layer` metadata, and enforce `validate_cyclonedx_sbom()` via `--validate-sbom`.
- **Dependency checker fail-closed guards (`tools/deps_check.py`, `.github/workflows/deps-check.yml`)**: Fail closed on missing release age (`age is None`), skip prereleases (`_is_prerelease()`), guard empty PyPI license strings, restrict `safe_candidates` to supported pinned targets (`==` in `pyproject.toml` with automated edits), and guard `chore/deps-update` pushes with bot authorship checks and `--force-with-lease`.

### Upgrade notes for derived projects
- Automatic via `python tools/boilerplate_upgrade.py upgrade --apply`: updates `tools/auto_release.py`, `tools/security_gate.py`, `tools/deps_check.py`, `.github/workflows/{auto-release,deps-check,release,security-scan}.yml`, and the matching unit tests.

### Pull requests
- fix: harden auto-release, security-gate SHA binding, SBOM validation, and deps_check (#28)

## [v1.1.7] - 2026-12-16

### Changed
- Synced `tools/security_gate.py` with StopWatch boilerplate `v1.7.2`: tightened `EXTERNAL_URL_ATTR_RE` to match `<script>`/`<link>` external CDN loads (avoiding false positives on plain `<a href="https://...">` links) and renamed `*_SECRET_GITIGNORE` constants to `*_REQUIRED_IGNORES`.

### Upgrade notes for derived projects
- Automatic via `boilerplate_upgrade.py upgrade --apply`: updates `tools/security_gate.py` cleanly.

### Pull requests
- chore(security): sync security_gate.py with StopWatch v1.7.2 (#22)

## [v1.1.6] - 2026-12-16

### Added
- **Blocking Release Security Gate, Credentials Check & `.gitignore` Verification (`tools/security_gate.py`, `.github/workflows/security-scan.yml`)**: Blocks Critical/High findings on every release (`release.yml` `security-gate` job), verifies credential filename & literal secret safety, verifies mandatory `.gitignore` secret/runtime patterns and absence of tracked ignored files (`git ls-files -i -c --exclude-standard`), supports time-boxed `.security-ignore.json` waivers, and publishes `SECURITY-REPORT-<tag>.md`, a CycloneDX 1.5 SBOM (`sbom-<tag>.cdx.json`), and SLSA provenance attestation (`actions/attest-build-provenance`).
- **Opt-In Dependency Check & License Policy (`tools/deps_check.py`, `tools/deps-policy.json`, `.github/workflows/deps-check.yml`, `.github/workflows/dependency-review.yml`)**: Report-only weekly dependency & license health report by default (`"auto_pr": false`, Dependabot `open-pull-requests-limit: 0`, 5-day cooldown); repositories can opt into grouped safe-update PRs via `tools/deps-policy.json`, `DEPS_AUTO_PR=true`, or manual `open_pr=true`.
- **Fleet Security Center & Sync (`tools/boilerplate_upgrade.py`)**: Extended `fleet --markdown` with live Security Gate / Dependabot / CodeQL / Secret Scanning / Push Protection status columns and added `security-sync --repo|--all-fleet`.
- **PR Quality & Budget Scorecards**: Added WCAG 2.1 AA landmark/label/heading browser audit (`tests/test_e2e_browser.py`), offline bundle size budget check (`tests/test_cli_and_bundler.py`), `.agents/skills/security-and-deps/` ↔ `.github/skills/security-and-deps/`, and hardened `.gitignore`.

### Upgrade notes for derived projects
- Automatic via `boilerplate_upgrade.py upgrade --apply`: installs `tools/security_gate.py`, `tools/deps_check.py`, `.github/workflows/{security-scan,deps-check,dependency-review}.yml`, `.github/dependabot.yml`, `tests/test_security_gate.py`, `tests/test_deps_check.py`, and synced `security-and-deps` skill, and merges hardened `.gitignore`, `ci.yml`, `release.yml`, and `tests/test_project_hygiene.py`.
- Add `tools/deps-policy.json` (`"auto_pr": false`) and run `python tools/boilerplate_upgrade.py security-sync --repo OWNER/NAME` to enable GitHub Dependabot alerts, secret scanning, push protection, and CodeQL.

### Pull requests
- feat: blocking release security gate, opt-in deps check & fleet security center (#20)

## [v1.1.5] - 2026-12-12

### Fixed
- **The help dialog owns the keyboard (B12).** It is now a native `<dialog>` opened with `showModal()`.
  - Before, `2` and `T` changed the view and theme behind it, and Shift+Tab reached the dock. Now no shortcut reaches the page while it is open, and Tab/Shift+Tab wrap inside it.
  - Escape closes only the uppermost layer: dialog, then drawer, then toast.
  - A tap outside the card closes it. Focus returns to the opener, or to the main area when the opener is gone.
- **The inspector drawer no longer strands focus or blocks the desktop (B13).**
  - Closed below 1200px, it is `inert`. Before, Tab landed on its off-screen close button.
  - Open, it takes focus and makes the rest of the page `inert`, with scroll locked. The backdrop stays live, so a tap beside the drawer closes it. Closing returns focus to the trigger.
  - Resizing across 1200px in either direction resets its class, backdrop, `aria-expanded`, `inert`, scroll lock and focus. Before, a drawer open at 390px left a backdrop covering the 1440px desktop.
- **Text contrast reaches 4.5:1 in every theme (B14).** Each theme keeps its identity:
  - Daylight Slate `--sky` `#0284c7` → `#0369a1` (labels, pills, code: 3.91 → 5.4:1 or more);
  - Daylight Slate `--mint` `#15803d` → `#157636` (status badge: 4.48 → 4.9:1 or more);
  - Tokyo Night `--text-muted` `#7882a6` → `#8790b4` (hints, labels: 4.11 → 4.9:1 or more).
  
  A browser test measures every visible text node against its composited background at 12 widths, in every theme and view, with the drawer and the dialog open.
- **View tabs follow the ARIA tabs pattern (B15).**
  - Roving `tabindex`: only the selected tab is in the Tab order.
  - Arrow keys, Home and End move focus and selection together in both tab lists, skipping views a non-AI app does not have.
  - The mobile dock's tabs gained ids and `aria-controls`.
- **MiniMax prompts reach mmx exactly as typed (B16).**
  - The command preview used to embed the prompt, rewriting `"` to `'` and dropping apostrophes in the music command (`A "blue" café isn't plain` became `A blue café isnt plain`).
  - It now shows `python -m webapp_starter.cli mmx <modality> --prompt-file prompt.txt`, and **Save prompt.txt** downloads the exact UTF-8 text.
  - New `cli mmx` reads the file (BOM and one final line break dropped) and passes it as one argument. `--dry-run` prints the arguments without running anything.
  - On Windows, `mmx.default_run` starts the Node script behind npm's `mmx.cmd` shim directly. `cmd.exe` would otherwise cut arguments at line breaks and rewrite `%`, `"` and `^`, which is also a source of the truncation seen on Windows.
- The CLI prints UTF-8 on Windows consoles. JSON with a Unicode project name or prompt no longer fails with `UnicodeEncodeError`.

### Upgrade notes for derived projects
- **UI accessibility (project-owned `site/`, port by hand).** Take these from this release's `site/app.js`, `site/index.html` and `site/styles.css`:
  - the overlay functions (`setInspectorDrawer`, `reconcileLayout`, `setShortcutsModal`, `trapTab`, `onTabKeydown`);
  - the `<dialog id="shortcuts-modal">` markup and the `.modal-dialog` / `body.has-drawer-open` CSS;
  - `tabindex="-1"` + `aria-controls` on unselected tabs;
  - the three colour tokens.
  
  Then run `pytest -m browser`: the width sweep reports any remaining contrast or target problem in your own views.
- `src/<package>/mmx.py` is managed: `default_run` now bypasses npm's `mmx.cmd` on Windows. No action is needed unless you set `<PACKAGE>_MMX_CMD` to a custom `.cmd` wrapper; those are left as they are.

### Pull requests
- fix: modal help dialog, inert inspector drawer, contrast, ARIA tabs, exact MiniMax prompts (W5: B12–B16) (#13)

## [v1.1.4] - 2026-12-12

### Fixed
- **Installing or updating one app no longer empties another app's offline copy (B01).** All GitHub Pages sites of one owner share one origin and its Cache Storage.
  - `site/sw.js` used to delete every cache but its own on activation. Caches are now named `<slug>:<scope path>:v<VERSION>`, and the worker deletes only its own older versions and its own pre-scoping cache.
  - Reads go through its own cache (`caches.open(CACHE).then((cache) => cache.match(request))`), not every cache of the origin.
  - Runtime writes are awaited with `event.waitUntil` and limited to same-scope `200` responses (a partial `206` or a failed write no longer raises a service worker error).
  - A failed precache removes its half-made cache and leaves the working version in charge.
  - A browser test installs three apps on one loopback origin (two sharing a slug), one unrelated cache and a legacy cache. It then runs a failed and a successful update, stops the server, and opens every app offline in new tabs.
  - `CACHE` is now `VERSION` (a number): raise it after changing shell files.
- **The single-file build supports a defined subset and refuses the rest (B08).**
  - Stylesheet links and scripts are found in any attribute order. `media` is kept (print CSS stayed on screen before), and so is `type="module"` (it was stripped, which turned `export` into a syntax error). A `?query` on a local file works.
  - Relative CSS `url()` images and fonts are inlined as `data:` URIs.
  - The page is read with a small tokenizer instead of regexes over the whole file:
    - a `>` inside a quoted attribute value no longer cuts a tag short and hides the reference after it;
    - comments and the bodies of `<script>`, `<style>`, `<textarea>` and `<title>` are never treated as markup, so `"<img src='icon.png'>"` inside JavaScript is left exactly as written.
  - An inlined stylesheet keeps `title`, `id`, `class` and `nonce` as well as `media`.
  - A strict build fails on:
    - protocol-relative and external references;
    - any `@import`, `srcset`, bare `image-set()` strings, `<source>`/`poster` media and leftover `preload`/`icon` links;
    - `ping`, `xlink:href` and a `<meta>` refresh to another page, also on `<a>` (whose `href` stays allowed);
    - `import` statements and `import()` calls left in inlined scripts (they would resolve against the standalone file);
    - alternate and `disabled` stylesheets, which inlining would always apply;
    - a non-module `defer`/`async` script, and files outside `site/`.
  - Runtime requests in script code (`fetch`, `new Worker`) cannot be detected: keep them out of offline builds.
  - New browser tests open the starter bundle (AI and non-AI) and a fixture from an empty folder, with no network and service workers blocked. They check print media, module execution, the inlined CSS image, zero requests and a real theme switch.
- **`doctor` tells the truth (B10).**
  - It checks `project-status.json` (with the same validation as `status`), the manifest (JSON, required keys), the declared icon files (192 and 512 px), the service worker shell inventory and the manifest link. It reports a `checks` map, and `pwa_ready` is false when any of them fails.
  - Icon `sizes` and `purpose` are read as token lists (`"192x192 512x512"`, `"any maskable"`). The manifest link must be a real `<link rel="manifest" href>`, not a commented-out one, in either quote style.
  - An unreadable or non-UTF-8 `index.html` or `sw.js` is a failed check, not a traceback.
  - `mmx` reports `supported` against the minimum 1.0.31, separately from `installed`.
  - New `doctor --strict` exits 1 on any failing check. `--require-mmx` now also rejects an mmx version that is installed but unsupported.
  - Without mmx the base app still passes. CI runs `doctor --strict`.
- **Release assets are built only from a verified tag (B17).** `release.yml` runs only by dispatch: release on merge starts it on the new tag, or the owner runs it with an existing tag. Pushing a tag or publishing a release starts nothing. It:
  - refuses branches and non-`vX.Y.Z` refs, matching the whole value (a tag input with a newline is refused);
  - checks the tag against every version field and the CHANGELOG with the new `auto_release.py check-tag`, including `regex` fields whose replacement carries `{version}`;
  - runs the non-browser tests at that commit;
  - uploads from a separate job, the only one with write permission, after confirming the tag still points at the verified commit.
  
  Runs for one tag are serialized.
- The browser tests and `qa_capture.py` serve pages from a threaded server with a socket timeout. Chromium's idle speculative connections could block the single-threaded server, and with it `shutdown()`, so a run could hang until the CI timeout.

### Upgrade notes for derived projects
- **Service worker (project-owned `site/sw.js`, port by hand):** every Pages site of yours shares one origin, so the old "delete every other cache" activation wipes your other apps' offline copies. Copy `site/sw.js` from this release and set `APP` to your slug and `SHELL` to your files. If you have a custom worker, apply the four rules in `04. Documentation/BOILERPLATE-UPGRADES.md` § 8 instead. Installed copies download the shell once more on their next visit.
- `src/<package>/bundler.py` and `cli.py` are merge files. After the upgrade, run `python -m <package>.cli build`: a build that now fails names the unsupported feature (move classic `defer` scripts to the end of `<body>`, replace `srcset` with `src`, merge `@import`ed CSS). Then run `python -m <package>.cli doctor --strict` and fix what it reports.
- `.github/workflows/release.yml` is a merge file: take the new one whole unless you changed it. If your `tools/release.json` lists `publish` workflows other than `release.yml`, give them `workflow_dispatch` too.

### Pull requests
- fix: scoped service worker, strict offline bundle, truthful doctor, verified release assets (W4: B01, B08, B10, B17) (#12)

## [v1.1.3] - 2026-12-12

### Fixed
- **Bootstrap no longer records a lineage it cannot prove (B06).** Before, it recorded the upstream tag's commit as `revision` whatever the copy really came from. A copy of `main` after the tag then upgraded from the wrong base, and upstream changes landed as silent overwrites.
  - It records `verified: true` only when `HEAD` is the tag's commit, or the checkout is a clone of the boilerplate with `HEAD` on an upstream branch.
  - A *Use this template* copy or an archive gets `verified: false` and an empty `revision`, plus `source_revision` (its own `HEAD`) for the record. Bootstrap's output says to run `verify --write` after the first commit.
  - New `boilerplate_upgrade.py verify [--write]` finds the oldest upstream commit, from the version's tag to the next release, whose managed files equal the project's, and records it. When none matches it shows the closest commit and the differing files.
  - `version` reports `unverified`, and `upgrade --apply` refuses such a baseline until it is verified, adopted with `--revision`, or chosen with `--from`.
- **`upgrade --apply --managed-only` no longer marks a release as fully applied (B07).** Before, it moved `version`/`revision` to the target, so the skipped merge files never showed up in a later plan.
  - It now writes them to `boilerplate.pending` and leaves the version where it was.
  - `version` and `upgrade --check` report `partial`. A full `upgrade --apply` brings the merge files in, clears `pending` and advances the lineage. Running it again is a no-op.
  - New `--from X.Y.Z` on `upgrade --check|--plan|--apply` re-plans from an older release, to recover a lineage an earlier `--managed-only` run overstated. Combined with `--managed-only`, it records that older release as the baseline plus the pending merge work, so a later plain `upgrade --apply` finishes it.
- **`fleet` no longer reports unknown as healthy (B19).**
  - CI health is read from each sibling's own CI workflow (`ci_workflow` in `tools/siblings.json`) on the default branch's head commit. When release on merge made that head (no workflow runs on it), the check uses the head of the pull request it merged. Pages, CodeQL and dependency-graph runs never count. The commits are read once per sibling, so runs are always judged against the commits they were fetched for.
  - The states are `verified`, `failed`, `pending` and `unknown`.
  - A sibling whose repository or status file cannot be read is `unavailable`.
  - `--fail-on-drift` now also fails on `unavailable`, CI `failed`/`unknown`, and derived siblings that are `unverified` or `partial`.
- `gh` output with non-ASCII text (commit messages) no longer crashes `fleet` on Windows: it is decoded as UTF-8.

### Upgrade notes for derived projects
- Run `python tools/boilerplate_upgrade.py version`.
  - Projects bootstrapped before this release keep their lineage as it is (no `verified` key: trusted as before).
  - If you ever ran `upgrade --apply --managed-only`, your recorded version may claim merge files you never received. Check with `upgrade --plan --from <the last version you fully merged>` and apply with `--from` if it lists merge files.
- `tools/boilerplate_upgrade.py` is managed; the `upgrade` skill (both trees) explains the new `unverified` / `partial` states.

### Pull requests
- fix: proven lineage, pending managed-only upgrades, honest fleet health (W3: B06, B07, B19) (#11)

## [v1.1.2] - 2026-12-12

### Fixed
- **Generated projects pass their own test suite.** Four tests assumed the template's own identity: the registry, the self-version, the rename and the lineage. A fifth missed the files under the renamed package. Every new app failed these.
  - Manifest classification now maps `src/<package>/` back to the boilerplate's path (`boilerplate_upgrade.canonical_path`).
  - Template-only tests skip in a generated project, and project-specific assertions run there instead: identity, empty registry, recorded lineage, and the refusal of a second bootstrap.
- **Non-AI apps (`--without-mmx`) pass the browser suite and QA capture.**
  - The browser tests run every layout case for both AI and non-AI pages. In non-AI mode they assert that no AI-only element is rendered or reachable with real Tab presses, and that the `2` shortcut does nothing.
  - `qa_capture.py` skips the AI views in non-AI apps (shot 6 shows the Offline view) and waits for theme notices to clear before each screenshot.
- **New projects get their own onboarding (B20).**
  - Bootstrap rewrites the README's intro (banner text, title, description) and its *Create a New App from This Template* step. The new project gets its own setup step with a canonical link to the upstream boilerplate.
  - It removes the template-only checklist step and *Copy Bootstrap CLI* button from `site/index.html`.
  - It sets the page's `<meta name="description">` from `--description`, and starts the CHANGELOG with an `[Unreleased]` section.
  - Non-AI pages hide the MiniMax sentence, metric tile and shortcut hints, and show an *Installable* tile and a `1 / 3` shortcut row instead.
- **Bootstrap changes only the version pill** in `site/index.html`. Before, it rewrote every `vX.Y.Z` on the page.
- **`tools/auto_release.py` handles a project's first releases.**
  - A repository without any tag no longer crashes `prepare`: its first release counts the PRs of the newest 500 first-parent commits (`"first_release_scan"` in `tools/release.json`; a note says when the limit cut the history short).
  - Tags inherited from the boilerplate (`v1.0.0`, `v1.1.0` in a clone) are ignored when looking for the last release, because they are newer than the project's version.
  - A release whose tag already exists stops with instructions, instead of reusing that tag on the wrong commit.

### Added
- CI job **`generated app`**: bootstraps *Harbor studio* (Python 3.13) and *Harbor plain* `--without-mmx` (Python 3.11) from the PR's tree and commits each to a fresh Git index. It installs each one editable and checks that imports resolve to the generated package. It then runs `status`, `doctor`, `models`, `build`, the console script, `version --offline`, `registry --check`, `security_audit.py`, the full test suite with browser tests, and `qa_capture.py` (6 screenshots). In a derived project the job skips itself.

### Upgrade notes for derived projects
- Managed this time: `tools/auto_release.py`, `tools/qa_capture.py`, `tests/test_bootstrap.py`, `tests/test_boilerplate_upgrade.py` and `tests/test_auto_release.py`. They now pass in a derived project: run the full suite after the upgrade.
- Merge files: review the `tests/test_e2e_browser.py` hunk (every layout case runs for both MiniMax modes) and the new `generated` job in `.github/workflows/ci.yml`. The job skips itself in a project, so you may also leave it out.
- Project-owned files you may want to update by hand:
  - In `site/index.html`, `site/styles.css` and `site/app.js`: the `mmx-feature` / `mmx-off-feature` pairs (hero sentence, metric tile, shortcut rows) and the `.mmx-off-feature` CSS rule.
  - Your README intro and onboarding steps, if they still describe the template.
  - In `CHANGELOG.md`: an `## [Unreleased]

### Changed
- Synced `tools/security_gate.py` with StopWatch boilerplate `v1.7.2`: tightened `EXTERNAL_URL_ATTR_RE` to match `<script>`/`<link>` external CDN loads (avoiding false positives on plain `<a href="https://...">` links) and renamed `*_SECRET_GITIGNORE` constants to `*_REQUIRED_IGNORES`.

### Upgrade notes for derived projects
- Automatic via `boilerplate_upgrade.py upgrade --apply`: updates `tools/security_gate.py` cleanly.` heading above the newest version.
- If your repository was **cloned** from the boilerplate (not created with *Use this template*), it may carry the boilerplate's tags. Release on merge now ignores tags newer than your version. A clash is reported when your own version reaches one of them: delete it then, with `git push origin :refs/tags/vX.Y.Z`.

### Pull requests
- fix: generated projects pass their own suite, non-AI QA, project onboarding (#10)

## [v1.1.1] - 2026-12-12

### Fixed
- **`tools/bootstrap.py` can no longer lose work.**
  - It refuses to run on a checkout that is already initialized: `src/webapp_starter/` is missing, or `project-status.json` is not the template's. It also refuses when the new `src/<package>/` folder already exists. Before, a second run reset a stage-04 project to 00 and dropped its lineage, and an existing `src/<package>/` was deleted.
  - The whole transformation is built in memory, and every generated JSON, TOML and Python file is parsed before anything is written. Writes are atomic. A failure partway through restores every file and removes the new package folder.
  - `--dry-run` writes nothing.
  - Binary files moved with the package are carried over as they are; only JSON, TOML and Python files are decoded and parsed.
  - `--render-banner` runs after the project is written. If the renderer fails, bootstrap exits 1 with `banner_error` and the command to rerun, and the project stays initialized.
- **Bootstrap accepts ordinary metadata and rejects invalid input before writing.**
  - Names with quotes (`My "Blue" App`) and Unicode descriptions (`Grüezi Zürich`) work. Before, they broke `manifest.webmanifest` parsing or failed on a regex escape after the package had already moved.
  - Each file type gets its own escaping: JSON/Python/TOML string bodies, HTML entities.
  - Slugs must be valid PyPA names made of single-hyphen words, not a Python keyword, a standard-library module or the template's own slug (`ocean-` is refused).
  - `--version` must be `MAJOR.MINOR.PATCH`. Names refuse line breaks, `<`, `>` and `*/`.
  - `--github-user` follows GitHub's login rules: 1–39 letters, digits and single inner hyphens.
  - Errors exit with code 2 and a message.
- **`cli status` never replaces a broken `project-status.json`.**
  - Unreadable, malformed JSON, non-object and schema-invalid files (`name` or `slug` missing, a bad stage, a non-string field) fail with a message and the original bytes kept. Before, `--stage 03` silently overwrote them with defaults.
  - Valid files are updated atomically, keeping unknown keys and the `boilerplate` lineage. A failed write is reported as an error and leaves no temp file.
  - A missing file is created only when `--stage` or `--focus` asks for an update.
- **`tools/install_harness_rules.py` edits only its marker block.**
  - Indentation, repeated blank lines, trailing spaces, CRLF or lone-CR line endings, a BOM and a missing final newline all survive install → reinstall → uninstall byte for byte.
  - Broken, reversed or duplicated markers stop that file with an `error` entry, and it is left unchanged.
  - Writes are atomic.
- **`tools/security_audit.py` no longer prints what it found.** Findings report the rule, relative file and line only. The matched secret or personal path is never stored or echoed.

### Added
- `tests/test_data_safety.py` (managed): hash-inventory and byte-comparison regressions for the cases above, all in disposable copies and fake home directories. The bootstrap cases skip in generated projects.

### Upgrade notes for derived projects
- `upgrade --apply` brings the fixed `tools/security_audit.py`, `tools/install_harness_rules.py` and the new test as managed files.
- `tools/bootstrap.py` is managed, so `upgrade --apply` replaces it, but it only runs once: in an initialized project it now refuses to run and changes nothing.
- `src/<package>/cli.py` is a merge file: review the `cmd_status` hunk (`read_project_status`, `_write_json_atomic`). Then run `python -m <package>.cli status` once, to confirm your `project-status.json` still validates (stage `00`–`05`, string fields).
- Scripts that parsed the audit's old `-> <snippet>` output must use `[rule] file:line` instead.

### Pull requests
- fix: data safety in bootstrap, status updates, harness rules and audit output (#9)

## [v1.1.0] - 2026-12-12

### Added
- **One-time GitHub setup** for new repositories (`05. Go-Live/RELEASE.md` § 0, linked from the README quick start, the user manual and `bootstrap.py`'s `github_setup` output): branch protection, the `RELEASE_TOKEN` secret (one owner token reused across repositories, phone-browser route, expiry), and the approval fallback without it.
- **Release on merge** for every repository built from the boilerplate: `.github/workflows/auto-release.yml` + `tools/auto_release.py` (managed) and the project's `tools/release.json` (project-owned). Every merged pull request publishes a release — 1–4 PRs → patch, 5+ → minor, major only by the owner (`bump: major`). The workflow bumps every configured version field, rolls the CHANGELOG (with the list of PRs), opens the `release/vX.Y.Z` pull request, waits for its required checks, merges it, tags the merge commit and starts the publish workflows. `tests/test_auto_release.py` covers the rule, version files and CHANGELOG formats.
- CI step *Versions are bumped only by the release workflow* (`tools/auto_release.py guard`) fails any pull request that changes the version, so the rule holds for every harness and LLM.
- **Installable Web App (PWA)**: `site/manifest.webmanifest`, `site/sw.js` (precached shell, cache-first images, network-first with cache fallback) and `site/icons/` (`icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png`) make a deployed copy installable as an app from Chrome/Edge on Android, iOS and desktop, and keep the shell usable offline.
- **`tools/render_icons.py`**: Renders the icons from the brand mark of `site/index.html` (`python tools/render_icons.py [--accent "#f0c53c"]`).
- **PWA verification**: `tests/test_cli_and_bundler.py` checks manifest, icons and service-worker consistency plus the stripped bundle; `tests/test_e2e_browser.py` adds a live installability and offline-reload check.
- `cli doctor` reports `pwa_ready`; `cli serve` serves `.webmanifest` as `application/manifest+json`.
- `tests/test_project_hygiene.py::test_header_banner_corners_are_transparent` (skips when Pillow isn't installed).
- **Built with This Boilerplate**: README showcase and `04. Documentation/PROJECTS.md` registry of public siblings (Pocket Fables, IA Leilões, Grundkenntnistest Zürich, Sonic Sounds), rendered from `tools/siblings.json` with `python tools/boilerplate_upgrade.py registry --write`.
- **Related repos in every sibling**: `python tools/boilerplate_upgrade.py related --repo OWNER/NAME --dir <checkout> --check|--write` renders the closing `Related repos` section of a sibling README (the boilerplate plus the other public siblings, between `<!-- related-repos:start -->` and `<!-- related-repos:end -->`, line endings of the working copy kept). `fleet` reports `ok`, `stale` or `missing` per sibling, and `fleet-check` fails on a missing or stale section.
- **Boilerplate lineage & upgrades** (`tools/boilerplate_upgrade.py`, `tools/boilerplate-manifest.json`, `04. Documentation/BOILERPLATE-UPGRADES.md`): the contract shared with the M5Stack StopWatch Boilerplate — `version`, `adopt`, `upgrade --check/--plan/--apply`, `fleet` and `registry`. Upgrades rename upstream files like `bootstrap.py` did (`src/webapp_starter/` → `src/<package>/`) and merge each with `git merge-file`; upstream tags are fetched into `refs/boilerplate/tags/*` so they never clash with a project's own release tags. Lineage blocks in list form or with Portuguese keys are read too.
- `tools/bootstrap.py` records the `boilerplate` lineage (repo, version, tag commit, date) and `github.repository` in `project-status.json`, and drops the boilerplate's sibling showcase from the new project's README.
- Skills `boilerplate-upgrade` and `boilerplate-contribute`, the *Boilerplate Learning Proposal* issue template, and `01. Planning/PROJECT-REVIEW.md` (review of the four siblings).
- GitHub automation: `.github/workflows/fleet-check.yml` (weekly sibling lineage/CI report, boilerplate repo only), `.github/workflows/release.yml` (attaches the standalone offline HTML to every release), `.github/dependabot.yml` (GitHub Actions + pip), `.gitattributes` (LF, binary assets, Linguist hints), and a private security-advisory link in the issue chooser.
- `tests/test_boilerplate_upgrade.py`: lineage parsing, manifest coverage of every tracked file, registry sync, and end-to-end upgrades against throwaway Git repositories.

### Changed
- `HARNESS-RULES.md` rule 7: "ask before bumping" is replaced by release on merge (installed for Claude Code, Codex, Gemini/Antigravity, OpenCode and Kilo Code by `tools/install_harness_rules.py`).
- The banner's gold pill no longer shows the version (`MIT · Zero-Build`): releases run on GitHub's runners, which cannot re-render the banner; the README badge shows the version.
- `bundler.py` removes the `<!-- PWA-BEGIN -->` … `<!-- PWA-END -->` blocks of `site/index.html`, so the standalone offline HTML stays a pure single file.
- `tools/bootstrap.py` rewrites `name`, `short_name` and `description` in `site/manifest.webmanifest` for newly instantiated projects.
- The Playwright E2E suite now serves `site/` through the `cli serve` handler; `tools/qa_capture.py` does too (correct manifest MIME type).
- CI (`ci.yml`): least-privilege `permissions`, `concurrency`, pip cache, manual runs, a Ubuntu py3.11/py3.13 + Windows py3.13 matrix with the `[dev]` extras (Pillow-based icon and banner tests no longer skip), and a separate `browser` job that installs Chromium and runs the Playwright E2E + PWA installability suite, which CI never ran before.
- `pyproject.toml` uses the SPDX `license = "MIT"` + `license-files` form (setuptools ≥ 77); the table form is deprecated and setuptools stops accepting it on 2027-02-18.
- The service worker also registers on `[::1]` and `*.localhost` development hosts.
- `tests/test_project_hygiene.py` checks the version pill of `site/index.html` and the CHANGELOG release heading too.
- `SECURITY.md` points to GitHub private vulnerability reporting; blank issues are disabled in favor of the templates.

### Fixed
- `tools/security_audit.py` missed Windows profile paths written with escaped backslashes (as in Python or JSON source) and reported forward-slash paths under the macOS rule; both now count as `hardcoded_windows_user_path`.
- `mmx.extract_output_path()` dropped the drive letter of a bare Windows path line (`C:\Temp\out.png` → `\Temp\out.png`).
- `mmx` calls that failed still reported the newest file of the output folder (left over from an earlier run) as their output; the fallback now runs only for successful calls and only considers files written during the call.
- `tools/render_branding.py` painted the page dark behind the rounded banner card and saved an opaque PNG, so `header-banner.png` showed black wedges outside its corners on GitHub's light theme. The page background is now transparent and the screenshot uses `omit_background=True`; the banner was re-rendered.

### Upgrade notes for derived projects
- Copy `tools/auto_release.py`, `.github/workflows/auto-release.yml` and `tests/test_auto_release.py`; write `tools/release.json` for the project (version file, every other version field, CHANGELOG heading format, `check_workflows` that report the required checks, `publish` workflows). Add `workflow_dispatch` to the check and publish workflows and the guard step to the required CI job.
- Repository settings: protect the default branch (pull request + required checks) and turn on Actions → General → *Allow GitHub Actions to create and approve pull requests*. Add the repository secret `RELEASE_TOKEN` (the owner's fine-grained personal access token for the repository: Contents, Pull requests and Workflows read and write) so release pull requests run their checks without a manual approval.
- Copy `site/manifest.webmanifest`, `site/sw.js` and `site/icons/` (or run `python tools/render_icons.py`), add the two `PWA-BEGIN`/`PWA-END` blocks to `site/index.html`, strip them in your bundler, and map `.webmanifest` to `application/manifest+json` in your dev server. Installing as an app requires HTTPS or `localhost`.
- Record your lineage once: `python tools/boilerplate_upgrade.py adopt --version 1.0.1` (projects bootstrapped from `v1.0.1` with a hand-written or list-shaped `boilerplate` block can run it too; other boilerplates in a list are kept). From then on `upgrade --check` / `--apply` bring in managed fixes.
- The security-audit and `mmx.py` fixes are in managed files: `upgrade --apply` merges them into `tools/security_audit.py` and `src/<package>/mmx.py`. Re-run `python tools/security_audit.py` afterwards — it may now flag escaped Windows profile paths that slipped through before.
- `pyproject.toml` is project-owned: switch `license = { text = "MIT" }` to `license = "MIT"` + `license-files = ["LICENSE"]` and require `setuptools>=77` before 2027-02-18.
- Apply the same two-line change to your `tools/render_branding.py` (`background: transparent` on `html, body` and `omit_background=True` on `page.screenshot`), then re-run `python tools/render_branding.py`.

### Pull requests
- docs: require README banner, QA gallery & boilerplate lineage globally (#1)
- fix(branding): transparent corners on the header banner (#2)
- feat(pwa): make the deployed site installable as an app (#3)
- feat: Built with This Boilerplate, sibling upgrades & CI hardening (#4)
- Release on every merged PR for all boilerplate repositories (#5)
- fix(release): open release PRs with RELEASE_TOKEN so their checks run (#7)

## [v1.0.1] - 2026-12-09

### Added
- **Hybrid `00`–`05` Project Lifecycle Structure**:
  - `project-status.json` manifest tracking active stage (`00`–`05`) and focus for multi-agent handoffs.
  - `00. Requirements/REQUIREMENTS.md` (product brief and stable requirement IDs `APP-001`..`MOD-001`).
  - `01. Planning/PLAN.md` and `IDEAS.md` (milestones, architecture decisions, stage handoffs, and experiments).
  - `02. Implementation/README.md` and `MODULES.md` (implementation map to space-free `src/`, `site/`, `tools/` plus optional MiniMax `mmx 1.0.31+` boundaries).
  - `03. Testing/TESTING.md` and `BUG_REPORT.md` (requirement-to-check matrix, verification evidence log, and reusable debug-session tracker).
  - `04. Documentation/SKILLS.md` (agent skill inventory) alongside migrated `TECHNICAL.md`, `USER_MANUAL.md`, `STRUCTURE-POLICY.md`, `HARNESS-RULES.md`, and `header-banner.png`.
  - `05. Go-Live/RELEASE.md` (SemVer release, verification, and GitHub publishing checklist).
- **CLI `status` Command**: Added `python -m webapp_starter.cli status [--stage 00..05] [--focus "..."]` and surfaced `project_status` + `docs_dir` inside `cli doctor`.
- **Bootstrap Lifecycle Reset**: `tools/bootstrap.py` now resets `project-status.json` to stage `"00"` (`kind: "project"`), clears `03. Testing/BUG_REPORT.md` below `<!-- project-bug-log -->`, and resets `03. Testing/TESTING.md` below `<!-- project-evidence-log -->` for newly initialized apps.

### Changed
- Consolidated `docs/` into `04. Documentation/` as the single canonical documentation directory while preserving standard space-free Python/web roots (`src/`, `site/`, `tests/`, `tools/`).
- Upgraded GitHub Actions CI in `.github/workflows/ci.yml` to `actions/checkout@v7` and `actions/setup-python@v7` (eliminating Node.js 20 deprecation warnings).

## [v1.0.0] - 2026-12-09

### Added
- **Portable Python Core (`src/webapp_starter/`)**:
  - `paths.py`: Upward `pyproject.toml` root discovery with zero hardcoded user paths.
  - `mmx.py`: Optional MiniMax `mmx 1.0.31+` multimodal client pinned to `MiniMax-M4`, `MiniMax-H3-Image`, `MiniMax-H3`, `speech-2.8-hd` (+ direct `t2a_v2` HTTPS helper), `asr-1.0`, `MiniMax-VLM`, and `music-3.0` policy blocking `<= music-2.6`.
  - `bundler.py`: Single-file autonomous offline HTML bundler (`dist/<slug>-standalone.html`) asserting zero external CDN/font dependencies.
  - `cli.py`: `doctor [--require-mmx]`, `models`, `build`, and `serve` (strict `127.0.0.1` binding).
- **Zero-Build Mobile, Tablet & Desktop 3-Pane Web App (`site/`)**:
  - Responsive layout spanning Mobile (`< 768px` bottom dock + safe areas), Tablet (`768–1023px`), and Desktop 3-Pane (`>= 1024px / 1200px+` collapsible left rail + main workspace + docked live inspector).
  - 3 curated zero-FOUC themes (`midnight-gold`, `daylight-slate`, `tokyo-night`), keyboard shortcuts (`1`/`2`/`3`, `T`, `[`, `?`, `Esc`), Chrome Reading Mode meta tags, `prefers-reduced-motion`, `prefers-contrast: more`, `@media print`, and opt-in MiniMax sandbox (`data-mmx-enabled`).
- **Automation, QA & Global Harness Tooling (`tools/`)**:
  - `bootstrap.py` (`--name`, `--slug`, `--without-mmx`, `--render-banner`, `--dry-run`).
  - `render_branding.py` + `branding.json` generating signature `1120×360 @ 2x` `docs/header-banner.png`.
  - `qa_capture.py` capturing 6 deterministic multi-viewport screenshots with 0 console error, 0px overflow & `>= 44×44 px` tap target assertions.
  - `security_audit.py` scanning for API keys, private keys, DB credentials & hardcoded personal profile paths.
  - `install_harness_rules.py` non-destructively installing global standards across Antigravity/Gemini, Claude Code, Codex, OpenCode, and Kilo Code.
- **Harness- & LLM-Agnostic Governance & Automated Verification**:
  - Canonical `AGENTS.md`, `docs/STRUCTURE-POLICY.md`, `docs/HARNESS-RULES.md`, `docs/TECHNICAL.md`, `docs/USER_MANUAL.md`, `SECURITY.md`, thin pointers (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`), and 5 byte-synced skills in both `.agents/skills/` and `.github/skills/`.
  - Complete `pytest` unit, repo-tidiness hygiene, skill-parity, bootstrap, and Playwright multi-viewport E2E suite plus GitHub Actions CI.
