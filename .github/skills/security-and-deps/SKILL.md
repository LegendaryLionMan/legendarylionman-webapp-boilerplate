---
name: security-and-deps
description: >-
  Review Rust dependency and release security gates, scan credentials, path
  boundaries, local serving, remote update trust and workflows, and manage
  documented waivers and opt-in dependency automation.
---

# Security gate and Cargo dependency hygiene

## 1. Read-only and offline checks

```powershell
cargo run --locked -- audit
cargo run --locked --bin security -- --profile webapp --offline --fail-on high
cargo run --locked --bin deps-check -- --profile webapp --offline --markdown
```

The release security workflow blocks high or critical findings. Keep tracked credentials, private paths, environment files, private keys, credentialed URIs and ignored artifacts out of commits. Review both staged and untracked changes. Inspect the direct Cargo manifest and locked transitive dependency inventory. Use locked builds so checked dependencies match release builds.

For a report and CycloneDX SBOM create .tmp first and run:

```powershell
cargo run --locked --bin security -- --profile webapp --fail-on high --out .tmp/SECURITY-REPORT.md --sbom-out .tmp/sbom.cdx.json
```

Without --offline this check may perform network lookups. Keep generated reports and scratch files out of commits.

## 2. Threat review for Rust tools and browser runtime

- Generator: validate name, slug, version, source and destination; canonicalize roots and constrain resolved output paths. Reject symlinks or traversal that could write outside the intended project. Preview bootstrap and upgrade changes before mutation. Verify the tree is clean before applying updates, use temporary staging and recover safely from partial writes.
- Browser: bind loopback servers only to 127.0.0.1. Validate request paths and resolve assets inside configured site roots. Keep PWA cache scope isolated, reject remote asset references in standalone HTML, and never accept prompt or HTML content as executable application code.
- Rust: prefer safe APIs, contextual Result errors and explicit subprocess arguments; never interpolate untrusted strings into a shell. Review FFI pointer/length handling and ensure JS browser glue reads only valid Wasm memory ranges.
- Remote operations: inspect upstream repository URL, tag, revision and manifest before fetching/applying changes. Review generated release commands and workflow permissions. Use the approved release workflow rather than manually publishing tags. Keep secrets in the owner's GitHub secret storage or approved environment.

## 3. Waivers and dependency automation

Never waive a real secret or an unresolved critical vulnerability. For rare reviewed non-credential exceptions, record the exact finding ID, reason and expiration in .security-ignore.json. Expired waivers are blocking.

Automated dependency PRs default to off. Inspect live registry updates with:

```powershell
cargo run --locked --bin deps-check -- --profile webapp --markdown
```

This contacts dependency registries. Review licenses, version ranges, advisories, update rationale and Cargo.lock changes. To enable the weekly grouping of safe non-major updates, set auto_pr to true in tools/deps-policy.json, request the DEPS_AUTO_PR repository variable, or run the Dependency Check workflow with open_pr true. Review that repository-level change with the owner. The separate Dependabot configuration remains an explicit opt-in. The deps-check --apply-safe-updates flag writes Cargo.lock, so review candidates before using it.
