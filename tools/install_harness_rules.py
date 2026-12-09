"""tools/install_harness_rules.py — Non-destructive global harness rules installer.

Applies canonical engineering standards from ``04. Documentation/HARNESS-RULES.md`` into user-level
configuration files for Antigravity/Gemini, Claude Code, Codex, OpenCode, and Kilo Code
(plus optional Hermes opt-in via ``--include-hermes``) using delimited marker blocks so
existing user instructions are never overwritten.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_SOURCE = REPO_ROOT / "04. Documentation" / "HARNESS-RULES.md"

START_MARKER = "<!-- legendarylionman-standards:start -->"
END_MARKER = "<!-- legendarylionman-standards:end -->"
_BLOCK_RE = re.compile(
    re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
    re.DOTALL,
)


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


def _render_block(rules_body: str) -> str:
    return f"{START_MARKER}\n{rules_body.strip()}\n{END_MARKER}\n"


def _upsert_block(existing: str, block: str) -> str:
    if _BLOCK_RE.search(existing):
        return _BLOCK_RE.sub(lambda _m: block.rstrip("\n"), existing)
    stripped = existing.rstrip()
    if not stripped:
        return block
    return f"{stripped}\n\n{block}"


def _remove_block(existing: str) -> str:
    cleaned = _BLOCK_RE.sub("", existing)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return (cleaned + "\n") if cleaned else ""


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
    block = _render_block(rules_text)
    targets = target_paths(home_dir, include_hermes=include_hermes)

    report: dict[str, str] = {}
    missing_or_drifted = False

    for name, path in targets.items():
        existing = path.read_text(encoding="utf-8") if path.is_file() else ""

        if check_only:
            expected = _upsert_block(existing, block)
            if path.is_file() and existing == expected:
                report[name] = f"ok ({path})"
            else:
                report[name] = f"out_of_sync ({path})"
                missing_or_drifted = True
            continue

        if uninstall:
            if not path.is_file() or START_MARKER not in existing:
                report[name] = f"unchanged ({path})"
                continue
            updated = _remove_block(existing)
            if not dry_run:
                path.write_text(updated, encoding="utf-8")
            report[name] = f"{'would_remove' if dry_run else 'removed'} ({path})"
            continue

        updated = _upsert_block(existing, block)
        if path.is_file() and existing == updated:
            report[name] = f"up_to_date ({path})"
            continue
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(updated, encoding="utf-8")
        report[name] = f"{'would_update' if dry_run else 'installed'} ({path})"

    return (1 if missing_or_drifted else 0), report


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
