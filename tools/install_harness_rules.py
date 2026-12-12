"""tools/install_harness_rules.py — Non-destructive global harness rules installer.

Applies canonical engineering standards from ``04. Documentation/HARNESS-RULES.md`` into user-level
configuration files for Antigravity/Gemini, Claude Code, Codex, OpenCode, and Kilo Code
(plus optional Hermes opt-in via ``--include-hermes``) using delimited marker blocks so
existing user instructions are never overwritten: only the text between the markers is
ever changed, the rest of each file keeps its exact bytes (line endings, indentation,
blank lines, a BOM), writes are atomic, and broken or duplicated markers stop the run for
that file without touching it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_SOURCE = REPO_ROOT / "04. Documentation" / "HARNESS-RULES.md"

START_MARKER = "<!-- legendarylionman-standards:start -->"
END_MARKER = "<!-- legendarylionman-standards:end -->"


class MarkerError(ValueError):
    """The target file has a broken, reversed or duplicated standards block."""


def target_paths(home: Path, *, include_hermes: bool = False) -> dict[str, Path]:
    targets = {
        "antigravity_gemini": home / ".gemini" / "GEMINI.md",
        "claude_code": home / ".claude" / "CLAUDE.md",
        "codex": home / ".codex" / "AGENTS.md",
        "opencode": home / ".config" / "opencode" / "AGENTS.md",
        "kilocode": home / ".kilocode" / "rules" / "legendarylionman-standards.md",
    }
    if include_hermes:
        targets["hermes"] = home / ".hermes" / "SOUL.md"
    return targets


def _render_block(rules_body: str, newline: str = "\n") -> str:
    """The owned block, from the start marker to the end marker (no trailing newline)."""
    body = "\n".join(line.rstrip() for line in rules_body.strip().splitlines())
    return newline.join([START_MARKER, *body.split("\n"), END_MARKER])


def _newline_of(text: str) -> str:
    if "\r\n" in text:
        return "\r\n"
    if "\r" in text and "\n" not in text:
        return "\r"  # classic Mac line endings
    return "\n"


def _block_span(text: str) -> tuple[int, int] | None:
    """(start, end) of the one standards block, or None; MarkerError when markers are broken."""
    starts, ends = text.count(START_MARKER), text.count(END_MARKER)
    if starts == 0 and ends == 0:
        return None
    if starts != 1 or ends != 1:
        raise MarkerError(f"expected one {START_MARKER} ... {END_MARKER} block, found {starts} start / {ends} end markers")
    begin, finish = text.index(START_MARKER), text.index(END_MARKER)
    if finish < begin:
        raise MarkerError("the end marker comes before the start marker")
    return begin, finish + len(END_MARKER)


def _upsert_block(existing: str, rules_body: str) -> str:
    """Replace only the owned block, or append it; every other character is kept as it was.

    Appending adds one blank line before the block. The block ends with a newline only if the
    file did, so that ``_remove_block`` can restore the original bytes exactly.
    """
    newline = _newline_of(existing)
    block = _render_block(rules_body, newline)
    span = _block_span(existing)
    if span:
        return existing[: span[0]] + block + existing[span[1]:]
    if not existing or existing == "\ufeff":
        return existing + block + newline
    if existing.endswith(("\n", "\r")):
        return existing + newline + block + newline
    return existing + newline + newline + block


def _remove_block(existing: str) -> str:
    """Remove the owned block and the separator ``_upsert_block`` added; keep everything else."""
    span = _block_span(existing)
    if not span:
        return existing
    newline = _newline_of(existing)
    before, after = existing[: span[0]], existing[span[1]:]
    if after.startswith(newline):
        after = after[len(newline):]
    elif not after and before.endswith(newline + newline):
        # Appended to a file without a final newline: drop both separating newlines.
        return before[: -2 * len(newline)]
    if not after and before.endswith(newline + newline):
        before = before[: -len(newline)]  # the blank line added in front of an appended block
    return before + after


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    try:
        tmp.write_bytes(text.encode("utf-8"))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _read(path: Path) -> str:
    # Bytes, decoded without newline translation, so CRLF and a BOM survive unchanged.
    return path.read_bytes().decode("utf-8") if path.is_file() else ""


def install_rules(
    *,
    home: Path | None = None,
    rules_source: Path = DEFAULT_RULES_SOURCE,
    include_hermes: bool = False,
    dry_run: bool = False,
    check_only: bool = False,
    uninstall: bool = False,
) -> tuple[int, dict[str, str]]:
    home_dir = Path(home).resolve() if home is not None else Path.home()
    rules_text = rules_source.read_text(encoding="utf-8")
    targets = target_paths(home_dir, include_hermes=include_hermes)

    report: dict[str, str] = {}
    failed = False

    for name, path in targets.items():
        try:
            existing = _read(path)
            if uninstall:
                if not path.is_file() or _block_span(existing) is None:
                    report[name] = f"unchanged ({path})"
                    continue
                updated = _remove_block(existing)
                if not dry_run:
                    _atomic_write(path, updated)
                report[name] = f"{'would_remove' if dry_run else 'removed'} ({path})"
                continue

            updated = _upsert_block(existing, rules_text)
            if check_only:
                if path.is_file() and existing == updated:
                    report[name] = f"ok ({path})"
                else:
                    report[name] = f"out_of_sync ({path})"
                    failed = True
                continue
            if path.is_file() and existing == updated:
                report[name] = f"up_to_date ({path})"
                continue
            if not dry_run:
                _atomic_write(path, updated)
            report[name] = f"{'would_update' if dry_run else 'installed'} ({path})"
        except (MarkerError, UnicodeDecodeError, OSError) as exc:
            report[name] = f"error ({path}): {exc}; file left unchanged"
            failed = True

    return (1 if failed else 0), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install LegendaryLionMan global standards across AI harnesses")
    parser.add_argument("--home", type=Path, default=None, help="Override home directory (for testing)")
    parser.add_argument("--source", type=Path, default=DEFAULT_RULES_SOURCE)
    parser.add_argument("--include-hermes", action="store_true", help="Also append delimited block to ~/.hermes/SOUL.md")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if any target is missing or out of sync")
    parser.add_argument("--uninstall", action="store_true", help="Remove delimited standards block from targets")
    args = parser.parse_args(argv)

    rc, report = install_rules(
        home=args.home,
        rules_source=args.source,
        include_hermes=args.include_hermes,
        dry_run=args.dry_run,
        check_only=args.check,
        uninstall=args.uninstall,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
