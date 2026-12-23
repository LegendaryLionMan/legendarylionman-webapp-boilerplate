# Updating projects

Use `cargo run --locked -- upgrade version` to inspect lineage. Start from a clean branch. Review `cargo run --locked -- upgrade --plan --to TAG` and inspect upstream changes before using `--apply`. Review conflicts and preserve the project's identity and data. Run the [test matrix](../03.%20Testing/TESTING.md) and check the recorded revision before integration.

## Moving from the 1.x line

A major-version change replaces the former toolchain. Pin the previous updater with `--to v1.1.11` until the application is ready. A project without the updater needs a manual comparison. Migrate one application at a time in a separate branch, port only applicable modules and compare its exports with a known-good release. Keep the prior tag and original data until the migration passes. Never overwrite another template's lineage.

Use `cargo run --locked -- fleet --markdown` for a read-only report. Verify stale metadata independently. An available update and a failing application test are different findings. [Project registry](PROJECTS.md).
