---
name: boilerplate-upgrade
description: >-
  Inspect project lineage, compare trusted upstream versions, plan and apply
  manifest-classified three-way updates, and track sibling migration and CI
  status using the Rust generator.
---

# Boilerplate lineage and upgrades

Follow 04. Documentation/BOILERPLATE-UPGRADES.md. The generator uses the upstream manifest and exact Git revisions.

## 1. Inspect lineage

```powershell
cargo run --locked -- upgrade version --offline
cargo run --locked -- upgrade version
```

The first command reads local evidence. The second may contact upstream. Report recorded repository, version, revision, verification, pending files, latest version and status.

Lineage without a verified baseline needs explicit evidence. Compare managed files before writing the verified revision. Adoption writes the lineage and should be used only when the baseline version and commit are established.

```powershell
cargo run --locked -- upgrade verify --offline
cargo run --locked -- upgrade verify --write
cargo run --locked -- upgrade adopt --version X.Y.Z --revision COMMIT
```

If a baseline cannot be proven, obtain the owner's baseline. A v1 sibling requires a dedicated Rust migration rather than a routine v2 manifest apply.

## 2. Plan and apply a compatible Rust upgrade

Inspect upstream release notes, including Upgrade notes for derived projects. Without --offline the following checks may fetch trusted upstream refs into the repository. Worktree changes are not applied.

```powershell
cargo run --locked -- upgrade --check
cargo run --locked -- upgrade --plan
```

Review the target revision, categories, kept-local files, skipped project-owned content, proposed changes and conflicts. The local manifest also protects files classified as project-owned. Confirm a clean working tree before apply. The following command writes changes and creates a branch:

```powershell
cargo run --locked -- upgrade --apply
```

Conflicts prevent application, so resolve the proposed changes on a separate branch and rerun after review. Use --managed-only only if intentionally deferring merge files; the generator records pending paths and retains the old fully merged lineage. Later use a full apply to finish. Use --from/--to only for verified explicit revisions and --branch to select the destination branch.

Run the complete Rust verification loop and inspect the resulting diff before committing, pushing or opening a PR. Record manual project-owned changes from the upgrade notes.

## 3. Maintain fleet lineage

Fix reusable problems in the boilerplate first. Publish upgrade notes through the release workflow, then update each derived sibling.

```powershell
cargo run --locked -- fleet --offline
cargo run --locked -- fleet --json
cargo run --locked -- upgrade registry --check
```

Live fleet checks use GitHub and upstream information. Report unavailable data, migration-pending siblings, out-of-date lineage, failing CI/security and stale related-repository sections. Update tools/siblings.json with public repositories only (private repos require owner permission). Regenerate derived registry files with upgrade registry --write. To write a related-repos block in an intended checkout:

```powershell
cargo run --locked -- upgrade related --repo OWNER/NAME --dir CHECKOUT --write
```
