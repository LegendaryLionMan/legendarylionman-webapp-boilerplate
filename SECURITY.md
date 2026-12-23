# Security Policy

The [CodeQL workflow](.github/workflows/codeql.yml) checks Rust, JavaScript and GitHub Actions on changes to main, pull requests and a weekly schedule. Use advanced setup for this workflow. When adopting the template, review existing code scanning configuration before enabling a second analysis.

## Reporting a Vulnerability

If you discover a security or privacy issue in **WebApp Starter** (`legendarylionman-webapp-boilerplate`), please report it privately through the repository's **Security → Report a vulnerability** form (GitHub private vulnerability reporting) rather than filing a public issue.

## Threat Model

This template powers **local-first Rust and WebAssembly web applications** and optional standalone offline HTML bundles running on mobile, tablet, and desktop browsers.

| In scope | Out of scope |
| :--- | :--- |
| API key, token, private key, or credential leakage via Git history or diagnostics | Public multi-tenant cloud SaaS hosting |
| Hardcoded personal filesystem path leakage (`C:\Users\<user>`, `/Users/<user>`, `/home/<user>`) | Third-party browser extensions |
| Local dev server exposure (`cargo run --locked -- serve` binds to `127.0.0.1`) | External network infrastructure |
| Zero external CDN/tracking/analytics calls in offline standalone HTML bundles | User-modified third-party plugins |

## Secret-Handling Rules

1. **Never commit secrets or personal paths.** API keys, tokens, `.env*`, `*.key`, `*.pem`, and personal home paths must never appear in tracked files.
2. **Keep optional AI credentials user-local.** Optional MiniMax `mmx` credentials stay outside the repository in `~/.mmx/config.json` or `MINIMAX_API_KEY`. The command `cargo run --locked -- doctor` reports tool availability.
3. **Verify before every commit.** Run the local audit and offline release security gate.

```powershell
cargo run --locked -- audit
cargo run --locked --bin security -- --profile webapp --offline --fail-on high
```

## Blocking Release Gate & Dependency Health

Every GitHub Release runs `.github/workflows/security-scan.yml` as a blocking gate. The gate validates credentials, `.gitignore` coverage, tracked-ignored files, Rust and JavaScript static checks, RustSec advisories, and workflow hardening with `zizmor`. Each release attaches a security report (`SECURITY-REPORT-<tag>.md`), a CycloneDX 1.5 SBOM (`sbom-<tag>.cdx.json`), and a build provenance attestation.

Weekly Cargo dependency and license checks run in report-only mode by default (`"auto_pr": false` in `tools/deps-policy.json`).

Time-boxed non-credential exceptions use `.security-ignore.json`. Every waiver requires a reason and ISO `expires_at` (`YYYY-MM-DD`). Expired waivers fail the gate.
