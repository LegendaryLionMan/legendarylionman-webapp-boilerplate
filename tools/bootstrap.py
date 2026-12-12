"""tools/bootstrap.py — One-command initializer for new apps created from this boilerplate.

Renames the Python package (``src/webapp_starter`` -> ``src/<pkg>``), updates
project metadata, environment variable prefixes, site title, web app manifest,
branding config, tests, docs, and agent skills cleanly. Supports ``--without-mmx``
for non-AI web apps and ``--render-banner`` to regenerate
``04. Documentation/header-banner.png``.

Safety: every input is validated and the checkout is checked first (it must be the pristine
boilerplate, and the new package folder must not exist). The whole transformation is then
built in memory and every generated JSON, TOML and Python file is parsed before the first
byte is written. Writes are atomic per file; if one fails, every file written so far is
restored and the new package folder is removed, so a failed run leaves the checkout as it was.
``--render-banner`` runs only after that, on the initialized project: if the renderer fails,
the project stays initialized and the result's ``banner_error`` says how to rerun it.
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import html
import json
import keyword
import os
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_REPO = "LegendaryLionMan/legendarylionman-webapp-boilerplate"
TEMPLATE_PACKAGE = "webapp_starter"
TEMPLATE_SLUG = "webapp-starter"

# Lowercase words joined by single hyphens: a valid PyPA distribution name whose import
# name (hyphens -> underscores) is a plain identifier.
SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)$")
# GitHub logins: 1-39 letters, digits and single inner hyphens.
GITHUB_USER_RE = re.compile(r"^(?=.{1,39}$)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "dist", "node_modules", "qa_screenshots", ".tmp"}
TEXT_EXTENSIONS = {
    ".py", ".html", ".css", ".js", ".json", ".webmanifest", ".toml", ".md", ".yml", ".yaml", ".txt", ".cfg",
}


class BootstrapError(RuntimeError):
    """The checkout cannot be bootstrapped as asked; nothing was written."""


def validate_slug(slug: str) -> str:
    cleaned = slug.strip()
    if not (2 <= len(cleaned) <= 50) or not SLUG_RE.fullmatch(cleaned):
        raise ValueError(
            f"Invalid --slug {slug!r}: 2-50 lowercase letters and digits in words joined by single hyphens, "
            "starting with a letter (e.g. 'aura-studio')."
        )
    if cleaned == TEMPLATE_SLUG:
        raise ValueError(f"Invalid --slug {slug!r}: that is the boilerplate's own name; pick the project's name.")
    pkg = slug_to_package(cleaned)
    if keyword.iskeyword(pkg) or pkg in sys.stdlib_module_names or not pkg.isidentifier():
        raise ValueError(f"Invalid --slug {slug!r}: its import name {pkg!r} is a Python keyword or standard-library module.")
    return cleaned


def validate_version(version: str) -> str:
    if not SEMVER_RE.fullmatch(version):
        raise ValueError(f"Invalid --version {version!r}: use MAJOR.MINOR.PATCH without a prefix (e.g. '0.1.0').")
    return version


def validate_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned or len(cleaned) > 80:
        raise ValueError(f"Invalid --name {name!r}: 1-80 characters.")
    if _CONTROL_RE.search(cleaned) or any(bad in cleaned for bad in ("<", ">", "*/")):
        raise ValueError(f"Invalid --name {name!r}: no line breaks, tabs, '<', '>' or '*/'.")
    return cleaned


def validate_description(description: str) -> str:
    cleaned = description.strip()
    if not cleaned or len(cleaned) > 300 or _CONTROL_RE.search(cleaned):
        raise ValueError("Invalid --description: 1-300 characters on one line.")
    return cleaned


def validate_github_user(user: str) -> str:
    if not GITHUB_USER_RE.fullmatch(user):
        raise ValueError(f"Invalid --github-user {user!r}.")
    return user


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


def _git_out(root: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None


def _repo_of_url(url: str | None) -> str | None:
    match = re.search(r"github\.com[:/]+([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url or "")
    return match.group(1).lower() if match else None


def resolve_source(root: Path, template_version: str | None, *, resolve_revision: bool = True) -> dict[str, object]:
    """Which boilerplate commit this checkout is, and whether that is proven.

    Verified when the checkout's HEAD is the commit of the version's tag upstream, or when it
    is a clone of the boilerplate whose HEAD is on one of its remote branches. A copy made
    with "Use this template" (a new first commit) or a copy without Git cannot be proven:
    the revision stays unset and ``boilerplate_upgrade.py verify`` finds it later. The
    tag's commit is never recorded in place of an unproven HEAD.
    """
    head = _git_out(root, "rev-parse", "HEAD") if (root / ".git").exists() else None
    if head and resolve_revision and template_version:
        tag_commit = resolve_upstream_revision(template_version)
        if tag_commit and tag_commit == head:
            return {"revision": head, "verified": True, "source_revision": head}
    if head and _repo_of_url(_git_out(root, "remote", "get-url", "origin")) == UPSTREAM_REPO.lower():
        if _git_out(root, "branch", "-r", "--contains", head):
            return {"revision": head, "verified": True, "source_revision": head}
    return {"revision": None, "verified": False, "source_revision": head}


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
_TEMPLATE_ONLY_RE = re.compile(r"[ \t]*<!-- template-only:start[^>]*-->.*?<!-- template-only:end -->[ \t]*(?:\r?\n|\Z)", re.DOTALL)
_BRAND_VERSION_RE = re.compile(r'(<span class="brand-meta">v)\d+\.\d+\.\d+')
_META_DESCRIPTION_RE = re.compile(r'(<meta name="description" content=")[^"]*(")')


def _replace_block(text: str, marker: str, body: str) -> str:
    """Replace ``<!-- marker:start ... -->`` .. ``<!-- marker:end -->`` (markers included) with ``body``."""
    pattern = re.compile(rf"<!-- {marker}:start[^>]*-->.*?<!-- {marker}:end -->", re.DOTALL)
    return pattern.sub(lambda _m: body, text, count=1)


def project_readme_intro(name: str, description: str) -> str:
    safe_name, safe_description = html.escape(name), html.escape(description)
    return (
        f'<p align="center">\n  <img src="04.%20Documentation/header-banner.png" alt="{safe_name}" width="100%">\n</p>\n\n'
        f'<h1 align="center">{safe_name}</h1>\n\n'
        f'<p align="center">\n  {safe_description}<br>\n'
        f'  Built with the <a href="https://github.com/{UPSTREAM_REPO}">LegendaryLionMan WebApp Boilerplate</a>.\n</p>'
    )


def project_readme_onboarding(slug: str) -> str:
    return (
        "### 1. Set Up This Project\n\n"
        "```powershell\n"
        "# Install the editable package + QA tooling (Python 3.11+)\n"
        'pip install -e ".[dev]"\n'
        "```\n\n"
        f"`{slug}` was initialized from the [LegendaryLionMan WebApp Boilerplate](https://github.com/{UPSTREAM_REPO}); "
        "upstream fixes arrive with `python tools/boilerplate_upgrade.py upgrade --check` (see "
        "[Boilerplate Lineage & Upgrades](#boilerplate-lineage--upgrades)).\n\n"
        "Once on GitHub, protect the default branch and add the **`RELEASE_TOKEN`** repository secret so every "
        "merged pull request is released automatically — step by step in "
        "[`05. Go-Live/RELEASE.md` § 0](05.%20Go-Live/RELEASE.md#0-one-time-github-setup-new-repository)."
    )


def split_banner_title(name: str) -> tuple[str, str]:
    parts = name.strip().split()
    if len(parts) >= 2:
        return parts[0].upper(), " ".join(parts[1:]).upper()
    upper = name.strip().upper()
    return upper, "STUDIO"


def _escape_name(name: str, suffix: str) -> str:
    """The project name as it must appear inside a file of this type."""
    if suffix in {".json", ".webmanifest", ".py", ".toml"}:
        return json.dumps(name, ensure_ascii=False)[1:-1]  # a valid string body in all four
    if suffix == ".html":
        return html.escape(name, quote=True)
    return name  # Markdown, YAML, comments in CSS/JS: the plain text


def _write_bytes(path: Path, data: bytes) -> None:
    """Atomic write: a sibling temp file, then ``os.replace``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.bootstrap-tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def _preflight(root: Path, pkg: str) -> None:
    old_pkg_dir = root / "src" / TEMPLATE_PACKAGE
    if not (old_pkg_dir / "__init__.py").is_file():
        raise BootstrapError(
            f"{root} is already initialized or is not the boilerplate: src/{TEMPLATE_PACKAGE}/ is missing. "
            "Bootstrap runs once, on a fresh copy of the boilerplate."
        )
    status_path = root / "project-status.json"
    if status_path.is_file():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BootstrapError(f"project-status.json cannot be read ({exc}); fix it before bootstrapping.") from exc
        if not isinstance(status, dict) or status.get("kind") != "template" or "boilerplate" in status:
            raise BootstrapError(
                "This checkout is already initialized (project-status.json is not the boilerplate's template "
                "status). Bootstrap runs once, on a fresh copy of the boilerplate."
            )
    target = root / "src" / pkg
    if target.exists():
        raise BootstrapError(f"src/{pkg}/ already exists; move it away or pick another --slug. Nothing was changed.")


def _check_parses(rel: str, data: bytes) -> None:
    suffix = Path(rel).suffix.lower()
    if suffix not in {".json", ".webmanifest", ".toml", ".py"}:
        return  # other files (images, data moved with the package) are carried over as they are
    try:
        text = data.decode("utf-8")
        if suffix in {".json", ".webmanifest"}:
            json.loads(text)
        elif suffix == ".toml":
            tomllib.loads(text)
        elif suffix == ".py":
            ast.parse(text, filename=rel)
    except (ValueError, SyntaxError) as exc:  # UnicodeDecodeError is a ValueError
        raise BootstrapError(f"Generated {rel} would not parse ({exc}); nothing was written.") from exc


def _commit(root: Path, writes: dict[str, bytes], new_pkg_dir: Path, old_pkg_dir: Path) -> None:
    """Write every staged file; on any failure restore the originals and remove what was created."""
    originals: dict[Path, bytes | None] = {}
    try:
        for rel, data in writes.items():
            path = root / rel
            if path not in originals:
                originals[path] = path.read_bytes() if path.is_file() else None
            _write_bytes(path, data)
    except BaseException:
        for path, data in originals.items():
            try:
                if data is None:
                    if path.exists():
                        path.unlink()
                else:
                    _write_bytes(path, data)
            except OSError:
                pass
        shutil.rmtree(new_pkg_dir, ignore_errors=True)
        raise
    # Every new file is in place: only now remove the template package.
    shutil.rmtree(old_pkg_dir)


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
    name = validate_name(name)
    clean_slug = validate_slug(slug)
    version = validate_version(version)
    description = validate_description(description)
    github_user = validate_github_user(github_user)
    pkg = slug_to_package(clean_slug)
    env_prefix = pkg.upper()
    _preflight(root, pkg)

    template_version = _template_version(root)
    if upstream_revision is not None:
        source: dict[str, object] = {"revision": upstream_revision, "verified": True, "source_revision": upstream_revision}
    elif dry_run:
        source = {"revision": None, "verified": False, "source_revision": None}
    else:
        source = resolve_source(root, template_version, resolve_revision=resolve_revision)
    upstream_revision = source["revision"]  # type: ignore[assignment]
    upstream_patterns = _upstream_reference_patterns(root)

    old_pkg_dir = root / "src" / TEMPLATE_PACKAGE
    new_pkg_dir = root / "src" / pkg

    replacements: list[tuple[str, str]] = [
        ("LegendaryLionMan/legendarylionman-webapp-boilerplate", f"{github_user}/{clean_slug}"),
        ("legendarylionman-webapp-boilerplate", clean_slug),
        ("WEBAPP_STARTER", env_prefix),
        ("webapp_starter", pkg),
        ("webapp-starter", clean_slug),
    ]

    touched_files: list[str] = [f"rename: src/{TEMPLATE_PACKAGE} -> src/{pkg}"]
    writes: dict[str, bytes] = {}  # target path (relative, POSIX) -> new bytes

    def stage(rel: str, text: str) -> None:
        writes[rel] = text.encode("utf-8")
        if rel not in touched_files:
            touched_files.append(rel)

    def current_text(rel: str) -> str:
        if rel in writes:
            return writes[rel].decode("utf-8")
        return (root / rel).read_bytes().decode("utf-8")

    self_rel = Path("tools/bootstrap.py")
    template_pkg_prefix = f"src/{TEMPLATE_PACKAGE}/"
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        rel_posix = rel.as_posix()
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        in_package = rel_posix.startswith(template_pkg_prefix)
        target_rel = f"src/{pkg}/" + rel_posix[len(template_pkg_prefix):] if in_package else rel_posix
        raw = path.read_bytes()
        is_text = path.suffix.lower() in TEXT_EXTENSIONS or path.name in {".editorconfig", ".gitignore"}
        if rel == self_rel or _is_upstream_reference(rel_posix, upstream_patterns) or not is_text:
            if in_package:
                writes[target_rel] = raw  # moved as is
            continue
        try:
            # Decoded without newline translation, so each file keeps its line endings.
            original = raw.decode("utf-8")
        except UnicodeDecodeError:
            if in_package:
                writes[target_rel] = raw
            continue

        updated = original
        for old, new in replacements:
            updated = updated.replace(old, new)
        updated = updated.replace("WebApp Starter", _escape_name(name, path.suffix.lower()))

        if rel_posix == "pyproject.toml":
            updated = re.sub(r'^version\s*=\s*"[^"]+"', lambda _m: f'version = "{version}"', updated, flags=re.MULTILINE)
            updated = re.sub(
                r'^description\s*=\s*"[^"]+"',
                lambda _m: f"description = {json.dumps(description, ensure_ascii=False)}",
                updated,
                flags=re.MULTILINE,
            )
        elif target_rel == f"src/{pkg}/__init__.py":
            updated = re.sub(r'^__version__\s*=\s*"[^"]+"', lambda _m: f'__version__ = "{version}"', updated, flags=re.MULTILINE)
        elif rel_posix == "site/index.html":
            # Only the version pill (tools/release.json bumps the same field later).
            updated = _BRAND_VERSION_RE.sub(lambda m: f"{m.group(1)}{version}", updated)
            updated = _META_DESCRIPTION_RE.sub(lambda m: m.group(1) + html.escape(description, quote=True) + m.group(2), updated)
            updated = _TEMPLATE_ONLY_RE.sub("", updated)
            if without_mmx:
                updated = updated.replace('data-mmx-enabled="true"', 'data-mmx-enabled="false"')
        elif rel_posix == "site/manifest.webmanifest":
            manifest = json.loads(updated)
            manifest["name"] = name
            manifest["short_name"] = compact_short_name(name)
            manifest["description"] = description
            updated = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        elif rel_posix == "README.md":
            updated = re.sub(r"release-v\d+\.\d+\.\d+", lambda _m: f"release-v{version}", updated)
            updated = re.sub(r"/releases/tag/v\d+\.\d+\.\d+", lambda _m: f"/releases/tag/v{version}", updated)
            updated = re.sub(r"Release v\d+\.\d+\.\d+", lambda _m: f"Release v{version}", updated)
            updated = re.sub(r"`v\d+\.\d+\.\d+`", lambda _m: f"`v{version}`", updated)
            # The sibling showcase belongs to the boilerplate, not to the new project.
            updated = _SIBLINGS_SECTION_RE.sub("", updated)
            updated = _SIBLINGS_NAV_RE.sub("", updated)
            # Project identity and onboarding instead of the template's own (the upstream link stays canonical).
            updated = _replace_block(updated, "project-intro", project_readme_intro(name, description))
            updated = _replace_block(updated, "template-onboarding", project_readme_onboarding(clean_slug))

        if updated != original:
            stage(target_rel, updated)
        elif in_package:
            writes[target_rel] = raw

    # Update tools/branding.json cleanly
    branding_path = root / "tools" / "branding.json"
    if branding_path.is_file():
        title_white, title_gold = split_banner_title(name)
        branding = {
            "eyebrow": eyebrow or ("MOBILE · TABLET · DESKTOP 3-PANE · OFFLINE-READY"),
            "title_white": title_white,
            "title_gold": title_gold,
            "subtitle": name,
            "description": description,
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
        stage("tools/branding.json", json.dumps(branding, indent=2, ensure_ascii=False) + "\n")

    # Reset project-status.json to stage 00 for the newly instantiated project
    status_path = root / "project-status.json"
    if status_path.is_file():
        fresh_status: dict[str, object] = {
            "name": name,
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
                "verified": source["verified"],
            }
            if source.get("source_revision"):
                fresh_status["boilerplate"]["source_revision"] = source["source_revision"]
        stage("project-status.json", json.dumps(fresh_status, indent=2, ensure_ascii=False) + "\n")

    # The sibling registry belongs to the boilerplate: start the new project with an empty one.
    siblings_path = root / "tools" / "siblings.json"
    if siblings_path.is_file():
        stage(
            "tools/siblings.json",
            json.dumps({"schema_version": 1, "boilerplate_repo": UPSTREAM_REPO, "siblings": []}, indent=2) + "\n",
        )
    projects_path = root / "04. Documentation" / "PROJECTS.md"
    if projects_path.is_file():
        stage(
            "04. Documentation/PROJECTS.md",
            f"# Boilerplate Lineage\n\n**{name}** is built with "
            f"[`{UPSTREAM_REPO}`](https://github.com/{UPSTREAM_REPO}); the recorded version is in "
            "the `boilerplate` block of [`project-status.json`](../project-status.json).\n\n"
            "Check for upstream fixes with `python tools/boilerplate_upgrade.py version` and "
            "`upgrade --check` (see [`BOILERPLATE-UPGRADES.md`](BOILERPLATE-UPGRADES.md)). "
            "The public registry of sibling projects lives in the boilerplate's own `04. Documentation/PROJECTS.md`.\n",
        )

    # Reset 03. Testing/BUG_REPORT.md below <!-- project-bug-log --> so new projects start with a clean log
    bug_report_path = root / "03. Testing" / "BUG_REPORT.md"
    bug_marker = "<!-- project-bug-log -->"
    if bug_report_path.is_file():
        bug_text = current_text("03. Testing/BUG_REPORT.md")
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
            stage("03. Testing/BUG_REPORT.md", fresh_bug_report)

    # Reset 03. Testing/TESTING.md project evidence log below <!-- project-evidence-log -->
    testing_path = root / "03. Testing" / "TESTING.md"
    ev_marker = "<!-- project-evidence-log -->"
    if testing_path.is_file():
        testing_text = current_text("03. Testing/TESTING.md")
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
            stage("03. Testing/TESTING.md", fresh_testing)

    # Reset CHANGELOG.md for the newly instantiated project
    changelog_path = root / "CHANGELOG.md"
    if changelog_path.is_file() and not keep_changelog:
        today = date.today().isoformat()
        fresh_changelog = (
            f"# Changelog\n\n"
            f"All notable changes to **{name}** are documented in this file.\n\n"
            f"The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), "
            f"and this project adheres to [Semantic Versioning](https://semver.org/).\n\n"
            f"## [Unreleased]\n\n"
            f"## [v{version}] - {today}\n\n"
            f"### Added\n"
            f"- Initialized **{name}** (`{clean_slug}`) from `legendarylionman-webapp-boilerplate`.\n"
        )
        stage("CHANGELOG.md", fresh_changelog)

    for rel, data in writes.items():
        _check_parses(rel, data)
    if not dry_run:
        _commit(root, writes, new_pkg_dir, old_pkg_dir)

    banner_error = None
    if render_banner and not dry_run:
        # Runs after the project is written: a failure here does not undo the bootstrap.
        try:
            subprocess.run([sys.executable, str(root / "tools" / "render_branding.py")], check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            banner_error = f"{exc}. The project is initialized; rerun: python tools/render_branding.py"

    return {
        "banner_error": banner_error,
        "name": name,
        "slug": clean_slug,
        "package": pkg,
        "env_prefix": env_prefix,
        "version": version,
        "without_mmx": without_mmx,
        "dry_run": dry_run,
        "boilerplate_version": template_version,
        "boilerplate_revision": upstream_revision,
        "boilerplate_verified": source["verified"],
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

    try:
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
    except (ValueError, BootstrapError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if result.get("boilerplate_version") and not result.get("boilerplate_verified") and not args.dry_run:
        result["lineage_next_step"] = (
            "The boilerplate commit this copy came from is not proven yet (a 'Use this template' copy or no Git). "
            "After the first commit, run `python tools/boilerplate_upgrade.py verify --write`."
        )
    result["github_setup"] = [
        "Protect the default branch: pull request + required CI checks.",
        "Add the repository secret RELEASE_TOKEN (owner's fine-grained token: Contents, Pull requests, Workflows read/write).",
        "Steps: 05. Go-Live/RELEASE.md section 0. Enter the token on GitHub yourself, never in a chat.",
    ]
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result.get("banner_error"):
        print(f"WARNING: banner not rendered: {result['banner_error']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
