# Bug report

Use this file to resume a debug session, track defects, and keep the evidence behind each fix. Record release and acceptance checks in [`TESTING.md`](TESTING.md) and link them from findings when relevant.

## During a debug session

1. Read the active findings before testing. Update the matching case when a defect is already recorded. Assign the next unused `BUG-###` ID to a new finding and keep the ID if it is closed or reopened.
2. Record what you tested, what you saw, and how to repeat it. Distinguish source inspection, unit tests, Chromium E2E runs, and manual browser checks. Include the Git revision or working changes and viewport/OS setup.
3. Update the finding and active index together. Add a short debug-session entry with the affected IDs, what changed, and the next useful check.
4. Close a defect as fixed only after the relevant retest passes. Record the fix revision and outcome. If a retest is still pending, mark it **Fixed, retest pending**.

**Status:** `Open`, `Fixed, retest pending`, `Deferred`, or `Closed`.

**Severity:** `Critical` (data loss or unusable app), `High` (blocked core workflow), `Medium` (important issue with workaround), `Low` (minor or cosmetic).

Keep credentials, `.env` values, and raw logs out of Git. Keep project findings and debug sessions below `<!-- project-bug-log -->`; `cargo run --locked -- bootstrap` inherits these instructions and starts every new project with an empty log.

<details>
<summary>Copyable entries</summary>

**Active index row**

```markdown
| [BUG-001](#bug-001) | Short title | Severity | Status | Next action |
```

**Finding**

```markdown
### BUG-###

**Title.** Short description of the symptom.
**Current state.** Severity, status, and latest verification date and revision.
**Impact.** Who or what is affected. Link a requirement ID from `00. Requirements/REQUIREMENTS.md`.
**Setup.** Revision or working changes, OS, browser/viewport, and Rust version.
**Reproduction.** Steps or command, expected behavior, observed result, and frequency.
**Evidence.** Date, evidence type, and result. Link a file/line, test, or sanitized log.
**Diagnosis.** Suspected or confirmed root cause.
**Next action.** One concrete check or fix.
**Fix and retest.** Fix revision, retest setup, and result.
```

**Debug session**

```markdown
### YYYY-MM-DD · Short goal

- **Scope.** Revision, OS, and checks or viewports tested.
- **Result.** Commands run, outcomes, and affected BUG IDs.
- **Handoff.** Next action or missing evidence.
```

</details>

<!-- project-bug-log -->

## Active findings

| ID | Title | Severity | Status | Next action |
| :--- | :--- | :--- | :--- | :--- |
| *(none)* | — | — | — | — |

## Finding details

*(No open findings.)*

## Debug sessions

### 2026-12-17 · Nested checkout verification (TPL-009)

At `d8e022d`, a parent `.tmp` directory suppressed link, diagram, HTML and prose checks. A broken link produced zero errors.
After limiting exclusions to project-relative paths, `python -m pytest tests/test_documentation.py -q` passed seven tests on Windows.
Keep the nested checkout fixture when extending the excluded directories.
The full suite also rejected the linked worktree's `.git` file. Root hygiene now recognizes both Git metadata layouts.
