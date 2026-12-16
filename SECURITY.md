# Security Policy

## Reporting a Vulnerability

If you discover a security or privacy issue in **WebApp Starter** (`legendarylionman-webapp-boilerplate`), please report it privately through the repository's **Security → Report a vulnerability** form (GitHub private vulnerability reporting) rather than filing a public issue.

## Threat Model

This template powers **local-first, zero-build web applications** and optional standalone offline HTML bundles running on mobile, tablet, and desktop browsers.

| In scope | Out of scope |
| :--- | :--- |
| API key, token, private key, or credential leakage via Git history or diagnostics | Public multi-tenant cloud SaaS hosting |
| Hardcoded personal filesystem path leakage (`C:\Users\<user>`, `/Users/<user>`, `/home/<user>`) | Third-party browser extensions |
| Local dev server exposure (`cli serve` strictly binds to `127.0.0.1`, never `0.0.0.0`) | External network infrastructure |
| Zero external CDN/tracking/analytics calls in offline standalone HTML bundles | User-modified third-party plugins |

## Secret-Handling Rules

1. **Never commit secrets or personal paths.** API keys, tokens, `.env*`, `*.key`, `*.pem`, and personal home paths must never appear in tracked files.
2. **Keep optional AI credentials user-local.** Optional MiniMax `mmx` credentials stay outside the repository in `~/.mmx/config.json` or `MINIMAX_API_KEY`; `cli doctor` masks key previews.
3. **Verify before every commit.** Run the automated secret & path hygiene scanner and blocking release security gate:

```powershell
python tools/security_audit.py
python tools/security_gate.py --profile webapp --offline --fail-on high
```

4. **Blocking Release Gate & Dependency Health.** Every GitHub Release runs `.github/workflows/security-scan.yml` as a blocking gate (`credentials_check` + `.gitignore` completeness/tracked-ignored verification + `pip-audit` + `bandit` + `zizmor`) and attaches `SECURITY-REPORT-<tag>.md`, a CycloneDX 1.5 SBOM (`sbom-<tag>.cdx.json`), and SLSA provenance attestation (`actions/attest-build-provenance`). Weekly dependency checks run in report-only mode by default (`"auto_pr": false` in `tools/deps-policy.json`). Time-boxed non-credential exceptions use `.security-ignore.json` with `reason` and ISO `expires_at` (`YYYY-MM-DD`); expired waivers fail the gate.
