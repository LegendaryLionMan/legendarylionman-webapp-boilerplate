---
name: boilerplate-contribute
description: >-
  Promote reusable fixes and improvements from derived web apps to the Rust
  boilerplate, with focused tests, documentation and an upstream contribution
  that future sibling upgrades can consume.
---

# Upstream contributions

Use this skill when a derived project uncovers a shared defect or improvement. Read tools/boilerplate-manifest.json before modifying managed files.

## 1. Decide scope

Promote reusable Rust host or Wasm logic, security tooling, bootstrap and upgrade safeguards, CI, PWA and accessible responsive UI patterns. Keep app-specific branding, data, requirements, domain logic and pipeline details in the sibling.

## 2. Generalize and verify

- Replace app-specific identifiers with template defaults and remove private inputs, paths, credentials and data.
- Reproduce the issue with a focused test or a documented browser scenario. Add regression coverage when the current test suite would miss the failure.
- Preserve sibling-specific project-owned files and extension points.
- Synchronize documentation and mirrored skills, and add an Upgrade notes for derived projects subsection under CHANGELOG.md [Unreleased].
- Run cargo test --locked, cargo run --locked -- audit, cargo run --locked -- build and cargo run --locked -- upgrade registry --check. Run QA and security gates as required by the complete QA skill.

## 3. Deliver and roll out

Use a separate upstream checkout and branch from the default branch for the generalized change. Review diffs and tests before pushing or opening a PR. When opening a contribution remotely, include the sibling context, reproduction, and portability or migration notes. For a lightweight proposal use the repository's Boilerplate Learning Proposal issue template.

After the upstream release, use boilerplate-upgrade to plan and deliver the reusable change to derived projects. Cross-major migrations need their own planned work.
