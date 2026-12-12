"""tools/bootstrap.py — One-command initializer for new apps created from this boilerplate.

Renames the Python package (``src/webapp_starter`` -> ``src/<pkg>``), updates
project metadata, environment variable prefixes, site title, web app manifest,
branding config, tests, docs, and agent skills cleanly. Supports ``--without-mmx``
for non-AI web apps and ``--render-banner`` to regenerate
``04. Documentation/header-banner.png``.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_REPO = "LegendaryLionMan/legendarylionman-webapp-boilerplate"

SLUG_RE = re.compile(r"^[a-z][a-z0-9-]{1,48}$")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "dist", "node_modules", "qa_screenshots"}
TEXT_EXTENSIONS = {
    ".py", ".html", ".css", ".js", ".json", ".webmanifest", ".toml", ".md", ".yml", ".yaml", ".txt", ".cfg",
}


def validate_slug(slug: str) -> str:
    cleaned = slug.strip().lower()
    if not SLUG_RE.fullmatch(cleaned):
        raise ValueError(
            f"Invalid --slug {slug!r}: use lowercase letters, digits, and hyphens starting with a letter (e.g. 'aura-studio')."
        )
    return cleaned


def slug_to_package(slug: str) -> str:
    return slug.replace("-", "_")


def compact_short_name(name: str) -> str:
    """Return a home-screen label of at most 12 characters for the web app manifest."""
    cleaned = name.strip()
    if len(cleaned) <= 12:
        return cleaned
    first_word = cleaned.split()[0]
    return first_word if len(first_word) <= 12 else cleaned[:12]


def _template_version(root: Path) -> str | None:
    """Version of the boilerplate checkout being bootstrapped (read before anything is renamed)."""
    init_py = root / "src" / "webapp_starter" / "__init__.py"
    if init_py.is_file():
        match = re.search(r'^__version__\s*=\s*"([^"]+)"', init_py.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            return match.group(1)
    return None


def resolve_upstream_revision(version: str, repo: str = UPSTREAM_REPO) -> str | None:
    """Commit of the boilerplate tag ``v<version>`` (``git ls-remote``); ``None`` when offline."""
    try:
        out = subprocess.run(
            ["git", "ls-remote", "--tags", f"https://github.com/{repo}.git", f"refs/tags/v{version}", f"refs/tags/v{version}^{{}}"],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    refs = {ref: sha for sha, _, ref in (line.partition("\t") for line in out.splitlines())}
    return refs.get(f"refs/tags/v{version}^{{}}") or refs.get(f"refs/tags/v{version}")


def _upstream_reference_patterns(root: Path) -> list[str]:
    manifest = root / "tools" / "boilerplate-manifest.json"
    if not manifest.is_file():
        return []
    return list(json.loads(manifest.read_text(encoding="utf-8")).get("upstream_reference", []))


def _is_upstream_reference(rel_posix: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if pattern.endswith("/**"):
            prefix = pattern[:-3]
            if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
                return True
        elif fnmatch.fnmatchcase(rel_posix, pattern):
            return True
    return False


_SIBLINGS_SECTION_RE = re.compile(r"## Built with This Boilerplate\n.*?<!-- siblings:end -->.*?\n---\n\n", re.DOTALL)
_SIBLINGS_NAV_RE = re.compile(r'[ \t]*<a href="#built-with-this-boilerplate">[^<]*</a> ·\n')


def split_banner_title(name: str) -> tuple[str, str]:
    parts = name.strip().split()
    if len(parts) >= 2:
        return parts[0].upper(), " ".join(parts[1:]).upper()
    upper = name.strip().upper()
    return upper, "STUDIO"


def bootstrap_repo(
    *,
    root: Path,
    name: str,
    slug: str,
    description: str,
    github_user: str = "LegendaryLionMan",
    eyebrow: str | None = None,
    version: str = "0.1.0",
    without_mmx: bool = False,
    keep_changelog: bool = False,
    dry_run: bool = False,
    render_banner: bool = False,
    upstream_revision: str | None = None,
    resolve_revision: bool = True,
) -> dict[str, object]:
    root = Path(root).resolve()
    template_version = _template_version(root)
    if upstream_revision is None and resolve_revision and template_version and not dry_run:
        upstream_revision = resolve_upstream_revision(template_version)
    upstream_patterns = _upstream_reference_patterns(root)
    clean_slug = validate_slug(slug)
    pkg = slug_to_package(clean_slug)
    env_prefix = pkg.upper()

    old_pkg_dir = root / "src" / "webapp_starter"
    new_pkg_dir = root / "src" / pkg

    replacements: list[tuple[str, str]] = [
        ("LegendaryLionMan/legendarylionman-webapp-boilerplate", f"{github_user}/{clean_slug}"),
        ("legendarylionman-webapp-boilerplate", clean_slug),
        ("WEBAPP_STARTER", env_prefix),
        ("webapp_starter", pkg),
        ("webapp-starter", clean_slug),
        ("WebApp Starter", name.strip()),
    ]

    touched_files: list[str] = []

    if old_pkg_dir.is_dir() and old_pkg_dir != new_pkg_dir:
        if not dry_run:
            if new_pkg_dir.exists():
                shutil.rmtree(new_pkg_dir)
            shutil.move(str(old_pkg_dir), str(new_pkg_dir))
        touched_files.append(f"rename: src/webapp_starter -> src/{pkg}")

    self_rel = Path("tools/bootstrap.py")
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if rel == self_rel or _is_upstream_reference(rel.as_posix(), upstream_patterns):
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS and path.name not in {".editorconfig", ".gitignore"}:
            continue
        try:
            original = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        updated = original
        for old, new in replacements:
            updated = updated.replace(old, new)

        if rel.as_posix() == "pyproject.toml":
            updated = re.sub(r'^version\s*=\s*"[^"]+"', f'version = "{version}"', updated, flags=re.MULTILINE)
            updated = re.sub(
                r'^description\s*=\s*"[^"]+"',
                f'description = {json.dumps(description)}',
                updated,
                flags=re.MULTILINE,
            )
        elif rel.as_posix() == f"src/{pkg}/__init__.py" or (dry_run and rel.as_posix() == "src/webapp_starter/__init__.py"):
            updated = re.sub(r'^__version__\s*=\s*"[^"]+"', f'__version__ = "{version}"', updated, flags=re.MULTILINE)
        elif rel.as_posix() == "site/index.html":
            updated = re.sub(r"v\d+\.\d+\.\d+", f"v{version}", updated)
            if without_mmx:
                updated = updated.replace('data-mmx-enabled="true"', 'data-mmx-enabled="false"')
        elif rel.as_posix() == "site/manifest.webmanifest":
            manifest = json.loads(updated)
            manifest["name"] = name.strip()
            manifest["short_name"] = compact_short_name(name)
            manifest["description"] = description.strip()
            updated = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        elif rel.as_posix() == "README.md":
            updated = re.sub(r"release-v\d+\.\d+\.\d+", f"release-v{version}", updated)
            updated = re.sub(r"/releases/tag/v\d+\.\d+\.\d+", f"/releases/tag/v{version}", updated)
            updated = re.sub(r"Release v\d+\.\d+\.\d+", f"Release v{version}", updated)
            updated = re.sub(r"`v\d+\.\d+\.\d+`", f"`v{version}`", updated)
            # The sibling showcase belongs to the boilerplate, not to the new project.
            updated = _SIBLINGS_SECTION_RE.sub("", updated)
            updated = _SIBLINGS_NAV_RE.sub("", updated)

        if updated != original:
            touched_files.append(rel.as_posix())
            if not dry_run:
                path.write_text(updated, encoding="utf-8")

    # Update tools/branding.json cleanly
    branding_path = root / "tools" / "branding.json"
    if branding_path.is_file():
        title_white, title_gold = split_banner_title(name)
        branding = {
            "eyebrow": eyebrow or ("MOBILE · TABLET · DESKTOP 3-PANE · OFFLINE-READY"),
            "title_white": title_white,
            "title_gold": title_gold,
            "subtitle": name.strip(),
            "description": description.strip(),
            "pills": [
                {"label": "Mobile · Tablet · Desktop", "tone": "sky"},
                {"label": "Zero-Build Studio" if without_mmx else "Optional MiniMax M4 + H3", "tone": "pink"},
                {"label": "Autonomous Offline HTML", "tone": "mint"},
                {"label": f"v{version} · MIT", "tone": "gold"},
            ],
            "version": version,
            "device_badge": f"{clean_slug.upper()} · 127.0.0.1",
            "status_right": "0 CDNS · 0 OVERFLOW",
        }
        if not dry_run:
            branding_path.write_text(json.dumps(branding, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if "tools/branding.json" not in touched_files:
            touched_files.append("tools/branding.json")

    # Reset project-status.json to stage 00 for the newly instantiated project
    status_path = root / "project-status.json"
    if status_path.is_file():
        fresh_status: dict[str, object] = {
            "name": name.strip(),
            "slug": clean_slug,
            "kind": "project",
            "stage": "00",
            "focus": "Replace 00. Requirements/REQUIREMENTS.md with the product brief, target users, and acceptance criteria.",
            "github": {"repository": f"{github_user}/{clean_slug}"},
        }
        if template_version:
            # Lineage for `python tools/boilerplate_upgrade.py version|upgrade` (04. Documentation/BOILERPLATE-UPGRADES.md).
            if upstream_revision:
                fresh_status["template_revision"] = upstream_revision
            fresh_status["boilerplate"] = {
                "repo": UPSTREAM_REPO,
                "version": template_version,
                "revision": upstream_revision,
                "synced_at": date.today().isoformat(),
            }
        if not dry_run:
            status_path.write_text(json.dumps(fresh_status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if "project-status.json" not in touched_files:
            touched_files.append("project-status.json")

    # The sibling registry belongs to the boilerplate: start the new project with an empty one.
    siblings_path = root / "tools" / "siblings.json"
    if siblings_path.is_file():
        if not dry_run:
            siblings_path.write_text(
                json.dumps({"schema_version": 1, "boilerplate_repo": UPSTREAM_REPO, "siblings": []}, indent=2) + "\n",
                encoding="utf-8",
            )
        touched_files.append("tools/siblings.json")
    projects_path = root / "04. Documentation" / "PROJECTS.md"
    if projects_path.is_file():
        if not dry_run:
            projects_path.write_text(
                f"# Boilerplate Lineage\n\n**{name.strip()}** is built with "
                f"[`{UPSTREAM_REPO}`](https://github.com/{UPSTREAM_REPO}); the recorded version is in "
                "the `boilerplate` block of [`project-status.json`](../project-status.json).\n\n"
                "Check for upstream fixes with `python tools/boilerplate_upgrade.py version` and "
                "`upgrade --check` (see [`BOILERPLATE-UPGRADES.md`](BOILERPLATE-UPGRADES.md)). "
                "The public registry of sibling projects lives in the boilerplate's own `04. Documentation/PROJECTS.md`.\n",
                encoding="utf-8",
            )
        touched_files.append("04. Documentation/PROJECTS.md")

    # Reset 03. Testing/BUG_REPORT.md below <!-- project-bug-log --> so new projects start with a clean log
    bug_report_path = root / "03. Testing" / "BUG_REPORT.md"
    bug_marker = "<!-- project-bug-log -->"
    if bug_report_path.is_file():
        bug_text = bug_report_path.read_text(encoding="utf-8")
        if bug_marker in bug_text:
            prefix = bug_text.split(bug_marker, 1)[0].rstrip()
            fresh_bug_report = (
                f"{prefix}\n\n"
                f"{bug_marker}\n\n"
                f"## Active findings\n\n"
                f"| ID | Title | Severity | Status | Next action |\n"
                f"| :--- | :--- | :--- | :--- | :--- |\n"
                f"| *(none)* | — | — | — | — |\n\n"
                f"## Finding details\n\n"
                f"*(No open findings.)*\n\n"
                f"## Debug sessions\n\n"
                f"*(No debug sessions logged yet.)*\n"
            )
            if not dry_run:
                bug_report_path.write_text(fresh_bug_report, encoding="utf-8")
            if "03. Testing/BUG_REPORT.md" not in touched_files:
                touched_files.append("03. Testing/BUG_REPORT.md")

    # Reset 03. Testing/TESTING.md project evidence log below <!-- project-evidence-log -->
    testing_path = root / "03. Testing" / "TESTING.md"
    ev_marker = "<!-- project-evidence-log -->"
    if testing_path.is_file():
        testing_text = testing_path.read_text(encoding="utf-8")
        if ev_marker in testing_text:
            today = date.today().isoformat()
            prefix = testing_text.split(ev_marker, 1)[0].rstrip()
            fresh_testing = (
                f"{prefix}\n\n"
                f"{ev_marker}\n\n"
                f"## Project evidence\n\n"
                f"| Date | Scope | Result |\n"
                f"| :--- | :--- | :--- |\n"
                f"| {today} | Bootstrapped `{clean_slug}` v{version} | Pending initial verification run (`pytest`, `qa_capture.py`, `security_audit.py`). |\n"
            )
            if not dry_run:
                testing_path.write_text(fresh_testing, encoding="utf-8")
            if "03. Testing/TESTING.md" not in touched_files:
                touched_files.append("03. Testing/TESTING.md")

    # Reset CHANGELOG.md for the newly instantiated project
    changelog_path = root / "CHANGELOG.md"
    if changelog_path.is_file() and not keep_changelog:
        today = date.today().isoformat()
        fresh_changelog = (
            f"# Changelog\n\n"
            f"All notable changes to **{name.strip()}** are documented in this file.\n\n"
            f"The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), "
            f"and this project adheres to [Semantic Versioning](https://semver.org/).\n\n"
            f"## [v{version}] - {today}\n\n"
            f"### Added\n"
            f"- Initialized **{name.strip()}** (`{clean_slug}`) from `legendarylionman-webapp-boilerplate`.\n"
        )
        if not dry_run:
            changelog_path.write_text(fresh_changelog, encoding="utf-8")
        if "CHANGELOG.md" not in touched_files:
            touched_files.append("CHANGELOG.md")

    if render_banner and not dry_run:
        subprocess.run([sys.executable, str(root / "tools" / "render_branding.py")], check=True)

    return {
        "name": name.strip(),
        "slug": clean_slug,
        "package": pkg,
        "env_prefix": env_prefix,
        "version": version,
        "without_mmx": without_mmx,
        "dry_run": dry_run,
        "boilerplate_version": template_version,
        "boilerplate_revision": upstream_revision,
        "touched_count": len(touched_files),
        "touched_files": touched_files,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bootstrap a new app from legendarylionman-webapp-boilerplate")
    parser.add_argument("--name", required=True, help="Human-readable project name (e.g. 'Aura Studio')")
    parser.add_argument("--slug", required=True, help="Kebab-case repo & CLI slug (e.g. 'aura-studio')")
    parser.add_argument("--description", default="Cross-device web application built on legendarylionman-webapp-boilerplate.")
    parser.add_argument("--github-user", default="LegendaryLionMan")
    parser.add_argument("--eyebrow", default=None)
    parser.add_argument("--version", default="0.1.0")
    parser.add_argument("--without-mmx", action="store_true", help="Disable optional MiniMax AI panels in site/index.html")
    parser.add_argument("--keep-changelog", action="store_true", help="Preserve existing CHANGELOG.md entries")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files")
    parser.add_argument("--render-banner", action="store_true", help="Regenerate 04. Documentation/header-banner.png after bootstrapping")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)

    result = bootstrap_repo(
        root=args.root,
        name=args.name,
        slug=args.slug,
        description=args.description,
        github_user=args.github_user,
        eyebrow=args.eyebrow,
        version=args.version,
        without_mmx=args.without_mmx,
        keep_changelog=args.keep_changelog,
        dry_run=args.dry_run,
        render_banner=args.render_banner,
    )
    result["github_setup"] = [
        "Protect the default branch: pull request + required CI checks.",
        "Add the repository secret RELEASE_TOKEN (owner's fine-grained token: Contents, Pull requests, Workflows read/write).",
        "Steps: 05. Go-Live/RELEASE.md section 0. Enter the token on GitHub yourself, never in a chat.",
    ]
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
