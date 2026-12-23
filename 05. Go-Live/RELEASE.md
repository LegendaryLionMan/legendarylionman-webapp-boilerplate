# Go-Live & Release Checklist

Set up a new repository once using section 0. After setup, the workflow releases merged pull requests as described in section 2.

## 0. One-Time GitHub Setup (New Repository)

> [!WARNING]
> Only the repository owner should create or enter `RELEASE_TOKEN` on GitHub. Keep tokens out of chats, issues, and tracked files.

1. Open Settings → Branches and add a protection rule for the default branch (`main` or `master`).
2. Require a pull request before merging (0 approvals). Require status checks to pass, require branches to be up to date, and disable bypassing these settings.
3. Select the required CI checks. Use these Rust jobs for branch protection.
   - `verify (ubuntu-latest, Rust debug)`
   - `verify (ubuntu-latest, Rust release)`
   - `verify (windows-latest, Rust debug)`
   - `browser E2E (Rust, Chromium)`

   These checks now execute Rust commands and Chromium QA. For the boilerplate itself, also require `generated app (studio, Rust)` and `generated app (plain without MiniMax, Rust)` when configuring new branch protection.

4. Create an owner's fine-grained personal access token at <https://github.com/settings/personal-access-tokens/new>. Select the repository and grant read/write access for **Contents**, **Pull requests**, and **Workflows**. Copy the token while GitHub shows its value.
5. For later repositories, edit the existing token at <https://github.com/settings/personal-access-tokens> and add them under *Repository access*. If you need to regenerate the token, update the secret in every repository it covers.
6. Save the token as the repository secret **`RELEASE_TOKEN`** in Settings → Secrets and variables → Actions → New repository secret. You can also use `gh secret set RELEASE_TOKEN -R <owner>/<repo>`, which prompts for the value without echoing it. Use a repository secret because the workflow runs without an environment.
7. Verify that `gh secret list -R <owner>/<repo>` lists `RELEASE_TOKEN`.
8. If no token is configured, enable Settings → Actions → General → Workflow permissions → *Allow GitHub Actions to create and approve pull requests*. The workflow uses `GITHUB_TOKEN` and GitHub may hold its release PR checks until the owner clicks *Approve and run workflows*.
9. When a configured token expires, regenerate it and update `RELEASE_TOKEN` in every repository it covers.

## 1. Repository & Hygiene Readiness

- [ ] Confirm the branch (`main`), remote (`origin`), author, and clean `git status`. See [`04. Documentation/STRUCTURE-POLICY.md`](../04.%20Documentation/STRUCTURE-POLICY.md).
- [ ] Confirm `project-status.json` reflects the release stage and focus.
- [ ] Confirm all open defects in [`03. Testing/BUG_REPORT.md`](../03.%20Testing/BUG_REPORT.md) are resolved or explicitly deferred.
- [ ] Run the following verification commands and log evidence in [`03. Testing/TESTING.md`](../03.%20Testing/TESTING.md).

Read-only local checks and automated tests:

```powershell
cargo run --locked -- status
cargo run --locked -- doctor --strict
cargo test --locked
cargo run --locked -- audit
cargo run --locked --bin release -- check-current
cargo run --locked --bin deps-check -- --offline --markdown
cargo run --locked -- upgrade registry --check
```

Local build and QA generators, followed by the offline release security gate:

```powershell
cargo run --locked -- build
cargo run --locked -- qa --capture
cargo run --locked --bin security -- --offline --fail-on high --validate-sbom
```

- [ ] Visually inspect `04. Documentation/header-banner.png` and `qa_screenshots/*.png` if branding or UI changed.

## 2. Release on Merge

```mermaid
flowchart LR
    PR["Merge feature PR to main"] --> Auto["auto-release.yml\nbump files & CHANGELOG"]
    Auto --> RelPR["release/vX.Y.Z PR\nrequired CI checks"]
    RelPR --> Tag["Tag vX.Y.Z on merge SHA"]
    Tag --> Gate["release.yml\nverify + security-gate (SHA bound)"]
    Gate --> Pub["Publish GitHub Release\nbundle + SBOM + attestation"]
```

Every pull request merged into the default branch publishes a release. One to four pull requests since the previous tag trigger a patch (for example, `v1.4.2` → `v1.4.3`). Five or more trigger a minor release (`v1.4.3` → `v1.5.0`). The owner approves major releases through *Release on merge* → Run workflow → `bump: major`.

The workflow uses [`tools/release.json`](../tools/release.json) to select the version fields and publish steps. The Rust release command counts merged PRs, rolls `CHANGELOG.md`'s `[Unreleased]` entries into a dated section, lists the PRs, and runs any configured `after_bump` commands.

The CI step *Versions are bumped only by the release workflow* uses `cargo run --locked --bin release -- guard --base <base-ref>` to enforce the version-change rule. The workflow opens and updates its release PR using the repository secret `RELEASE_TOKEN` or the fallback described in section 0. It merges with `GITHUB_TOKEN` after the required checks pass, then tags the merge commit and dispatches publication.

| Event | What happens |
| :--- | :--- |
| PR merged into `main` | *Release on merge* picks the bump and updates the version fields in `Cargo.toml`, `Cargo.lock`, `tools/branding.json`, `site/index.html`, and `README.md`. It updates `CHANGELOG.md` and opens `release: vX.Y.Z`. |
| Required release PR checks pass | The workflow merges the PR, creates the tag on the merge commit and dispatches `release.yml` on that tag. |
| Tag verification and publication | `release.yml` checks the tag against every version field and the CHANGELOG using `cargo run --locked --bin release -- check-tag <tag>`. It builds the standalone offline bundle, tests the tagged commit, runs the blocking security scan on the same SHA, and publishes the verified HTML, security report, CycloneDX SBOM and provenance attestation. |
| Rebuild a published release's assets | Dispatch *Release* using the existing `vX.Y.Z` tag. The workflow verifies the tag and publishes the verified assets again. |
| Owner-approved major release | In GitHub Actions, dispatch *Release on merge* on the default branch with `bump: major`. |

### Rust v2 Migration Release

The boilerplate stays at version `1.1.11` while the Rust migration lands. Its release workflow skips automatic releases at that version until the owner dispatches the major release. After the migration PR merges and its checks succeed, the owner can release `v2.0.0` using GitHub Actions.

> [!WARNING]
> Dispatching the major release changes the remote repository by opening a release PR and, after its required checks succeed, creating a tag and publishing a release.

Remote action, equivalent to the Actions interface:

```powershell
gh workflow run auto-release.yml --ref main -f bump=major
```

In each pull request:

- [ ] Describe the change under `## [Unreleased]` in [`CHANGELOG.md`](../CHANGELOG.md).
- [ ] Add a `### Upgrade notes for derived projects` subsection when siblings must act.
- [ ] Leave version numbers, tags, and publishing to the release workflow.
- [ ] Sync modified skills identically between `.agents/skills/` and `.github/skills/`.

## 3. After the Merge

- [ ] *Release on merge*, the `release: vX.Y.Z` pull request, and *Release* succeeded. The GitHub Release includes notes and `dist/*-standalone.html`, security report, SBOM, and provenance attestation.
- [ ] If the run failed, fix the cause and dispatch *Release on merge* with `bump: auto`. A release PR that was merged but remains untagged is finished by the next run. For the deferred Rust v2 major release, retry with `bump: major`.
- [ ] If a tag exists but its publish run failed, dispatch *Release* on that tag.
- [ ] Pull `main` before starting new work.

## 4. Roll Out to Sibling Projects

- [ ] Run `cargo run --locked -- fleet --markdown` to check the status of registered siblings.
- [ ] For each derived sibling with an update available, review `cargo run --locked -- upgrade --check` and `cargo run --locked -- upgrade --plan` there. Review the project-specific changes and upgrade notes before applying an upgrade. Port relevant fixes manually to adopted siblings.
- [ ] Keep `tools/siblings.json` current and regenerate the registry with `cargo run --locked -- upgrade registry --write`.

> [!WARNING]
> Applying a boilerplate upgrade can overwrite managed files. Review the plan before applying and commit the resulting changes on a separate branch.

Local upgrade generator, after reviewing the plan:

```powershell
cargo run --locked -- upgrade --apply
```
