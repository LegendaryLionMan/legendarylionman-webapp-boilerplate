# Agent setup

The project ships with [local instructions](../AGENTS.md) and [nine paired skills](SKILLS.md). No global installation is required.

To preview managed instructions for a specific home directory, run `cargo run --locked -- harness --home PATH --dry-run`. Review each target before applying. Use `--check` to compare and `--uninstall` to remove managed sections. Preserve unrelated user instructions. Never store credentials or personal paths in this repository.
