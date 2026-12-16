"""tools/boilerplate_upgrade.py — Boilerplate lineage, upgrade engine and sibling fleet check.

Implements the cross-boilerplate contract of ``04. Documentation/BOILERPLATE-UPGRADES.md``
(shared with ``legendarylionman-m5stack-stopwatch-boilerplate``) for the WebApp Boilerplate:

  python tools/boilerplate_upgrade.py version  [--offline] [--json]
  python tools/boilerplate_upgrade.py adopt    --version X.Y.Z [--revision SHA]
  python tools/boilerplate_upgrade.py upgrade  --check | --plan | --apply [--to X.Y.Z] [--managed-only]
  python tools/boilerplate_upgrade.py fleet    [--markdown | --json] [--discover]
  python tools/boilerplate_upgrade.py registry --check | --write
  python tools/boilerplate_upgrade.py related  --repo OWNER/NAME --dir <checkout> --check | --write

Derived projects rename ``src/webapp_starter`` and the template identifiers (see
``tools/bootstrap.py``). Upgrades apply the same renames to the upstream files and merge
them file by file (``git merge-file``), so an upstream fix lands in the renamed package.
Upstream tags are fetched into ``refs/boilerplate/tags/*``, never into the project's own
``refs/tags/*``, so a project tag such as ``v1.0.0`` never collides with a boilerplate tag.
"""
from __future__ import annotations

import argparse
import base64
import fnmatch
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_REPO = "LegendaryLionMan/legendarylionman-webapp-boilerplate"
MANIFEST_PATH = "tools/boilerplate-manifest.json"
SIBLINGS_PATH = "tools/siblings.json"
STATUS_FILE = "project-status.json"
BRANDING_FILE = "tools/branding.json"
TAG_NAMESPACE = "refs/boilerplate/tags"
MAIN_REF = "refs/boilerplate/main"

# Identifiers of the template, as tools/bootstrap.py renames them in a derived project.
TEMPLATE_NAME = "WebApp Starter"
TEMPLATE_SLUG = "webapp-starter"
TEMPLATE_PACKAGE = "webapp_starter"

README_MARKERS = ("<!-- siblings:start -->", "<!-- siblings:end -->")
PROJECTS_MARKERS = ("<!-- siblings-table:start -->", "<!-- siblings-table:end -->")
PROJECTS_DOC = "04. Documentation/PROJECTS.md"
RELATED_MARKERS = ("<!-- related-repos:start -->", "<!-- related-repos:end -->")
RELATED_HEADING = "## Related repos"
BOILERPLATE_TITLE = "WebApp Boilerplate"
BOILERPLATE_SUMMARY = "Reusable GitHub template for zero-build, offline-capable web apps (Python tooling, plain HTML/CSS/JS)."

_SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
_SHA_RE = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")
_CHANGELOG_HEADING_RE = re.compile(r"^##\s+\[(v?\d+\.\d+\.\d+)\](?:\s*-\s*(\S+))?\s*$", re.MULTILINE)
_UPGRADE_NOTES_RE = re.compile(
    r"^###\s+Upgrade notes for derived projects\s*\n(.*?)(?=^###\s+|\Z)",
    re.MULTILINE | re.DOTALL | re.IGNORECASE,
)

# Key spellings seen in sibling lineage blocks (English and Portuguese).
_LINEAGE_KEYS = {
    "repo": ("repo", "repository", "repositorio", "repositório"),
    "version": ("version", "versao", "versão"),
    "revision": ("revision", "revisao", "revisão", "sha"),
    "synced_at": ("synced_at", "sincronizado_em", "data"),
}


# --------------------------------------------------------------------------- versions


def parse_semver(text: str) -> tuple[int, int, int]:
    match = _SEMVER_RE.fullmatch(str(text).strip())
    if not match:
        raise ValueError(f"Invalid semantic version: {text!r}")
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def normalize_version(text: str) -> str:
    major, minor, patch = parse_semver(text)
    return f"{major}.{minor}.{patch}"


def compare_semver(left: str, right: str) -> int:
    a, b = parse_semver(left), parse_semver(right)
    return (a > b) - (a < b)


def _status_for(current: str | None, latest: str | None) -> str:
    if latest is None:
        return "remote-unavailable"
    if current is None:
        return "untracked"
    cmp = compare_semver(current, latest)
    return "up-to-date" if cmp == 0 else ("update-available" if cmp < 0 else "ahead")


# --------------------------------------------------------------------------- lineage


def _pick(entry: dict[str, Any], field: str) -> Any:
    for key in _LINEAGE_KEYS[field]:
        if entry.get(key) not in (None, ""):
            return entry[key]
    return None


def read_lineage(state: dict[str, Any], repo: str = DEFAULT_REPO) -> dict[str, Any] | None:
    """Return the lineage entry of ``repo`` from a project-status.json payload.

    Accepts the standard ``boilerplate`` object, a list of such objects (a project built
    from several boilerplates) and Portuguese key spellings (``repositorio``/``versao``/
    ``revisao``). Returns ``{"repo", "version", "revision", "synced_at"}`` with a
    normalized version, or ``None`` when the project records no lineage for ``repo``.
    """
    block = state.get("boilerplate")
    entries = block if isinstance(block, list) else ([block] if isinstance(block, dict) else [])
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        entry_repo = str(_pick(entry, "repo") or "").strip()
        if entry_repo and entry_repo.lower() != repo.lower():
            continue
        if not entry_repo and len(entries) > 1:
            continue
        raw_version = _pick(entry, "version")
        try:
            version = normalize_version(raw_version) if raw_version else None
        except ValueError:
            version = None
        revision = _pick(entry, "revision") or state.get("template_revision")
        verified = entry.get("verified")
        pending = entry.get("pending") if isinstance(entry.get("pending"), dict) else None
        return {
            "repo": entry_repo or repo,
            "version": version,
            "revision": str(revision) if revision else None,
            "synced_at": _pick(entry, "synced_at"),
            # True: the revision is proven to be the upstream commit the project matches.
            # False: unproven (e.g. a "Use this template" copy); upgrades refuse until `verify`.
            # None: recorded before verification existed (trusted as before).
            "verified": verified if isinstance(verified, bool) else None,
            "source_revision": entry.get("source_revision"),
            # Work an earlier `upgrade --apply --managed-only` left for later (merge files).
            "pending": pending,
        }
    return None


def write_lineage(state: dict[str, Any], lineage: dict[str, Any], repo: str = DEFAULT_REPO) -> dict[str, Any]:
    """Store ``lineage`` for ``repo`` in ``state``; keeps other boilerplates of a list intact."""
    entry: dict[str, Any] = {
        "repo": repo,
        "version": lineage["version"],
        "revision": lineage["revision"],
        "synced_at": lineage.get("synced_at") or date.today().isoformat(),
    }
    for optional in ("verified", "source_revision", "pending"):
        if lineage.get(optional) is not None:
            entry[optional] = lineage[optional]
    block = state.get("boilerplate")
    if isinstance(block, list):
        kept = [
            item for item in block
            if not (isinstance(item, dict) and str(_pick(item, "repo") or "").lower() == repo.lower())
        ]
        state["boilerplate"] = [entry, *kept]
    else:
        state["boilerplate"] = entry
    state["template_revision"] = entry["revision"]
    return state


def _read_status(root: Path) -> dict[str, Any]:
    return json.loads((Path(root) / STATUS_FILE).read_text(encoding="utf-8"))


def _write_status(root: Path, state: dict[str, Any]) -> None:
    (Path(root) / STATUS_FILE).write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )


def _self_version(root: Path) -> str | None:
    branding = Path(root) / BRANDING_FILE
    if branding.is_file():
        try:
            return normalize_version(json.loads(branding.read_text(encoding="utf-8")).get("version", ""))
        except (ValueError, json.JSONDecodeError):
            pass
    return None


# --------------------------------------------------------------------------- manifest


def load_manifest(root: Path) -> dict[str, Any]:
    path = Path(root) / MANIFEST_PATH
    if not path.is_file():
        raise ValueError(f"Missing boilerplate manifest: {MANIFEST_PATH}")
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("managed", "merge", "project_owned"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"Invalid {MANIFEST_PATH}: '{key}' must be a list.")
    return data


def _match_pattern(rel_posix: str, pattern: str) -> bool:
    pat = pattern.replace("\\", "/").removeprefix("./")
    if pat.endswith("/**"):
        prefix = pat[:-3].rstrip("/")
        return rel_posix == prefix or rel_posix.startswith(prefix + "/")
    return fnmatch.fnmatchcase(rel_posix, pat)


def classify_path(rel_path: str, manifest: dict[str, Any]) -> str:
    """Classify a path (as named in the boilerplate) into project_owned, managed, merge or unclassified."""
    rel_posix = rel_path.replace("\\", "/").removeprefix("./")
    for category in ("project_owned", "managed", "merge"):
        if any(_match_pattern(rel_posix, pattern) for pattern in manifest.get(category, ())):
            return category
    return "unclassified"


def is_upstream_reference(rel_path: str, manifest: dict[str, Any]) -> bool:
    """Files that name the upstream boilerplate on purpose; bootstrap and upgrade never rename inside them."""
    rel_posix = rel_path.replace("\\", "/")
    return any(_match_pattern(rel_posix, p) for p in manifest.get("upstream_reference", ()))


# --------------------------------------------------------------------------- identity


def project_identity(root: Path, state: dict[str, Any] | None = None) -> dict[str, str]:
    """Return the names bootstrap gave this checkout (identical to the template's for the template)."""
    state = state if state is not None else _read_status(root)
    if state.get("kind") == "template":
        return {"name": TEMPLATE_NAME, "slug": TEMPLATE_SLUG, "package": TEMPLATE_PACKAGE, "repo": DEFAULT_REPO}
    slug = str(state.get("slug") or TEMPLATE_SLUG)
    package = str(state.get("package") or slug.replace("-", "_"))
    github = state.get("github") if isinstance(state.get("github"), dict) else {}
    repo = str(github.get("repository") or github.get("repositorio") or "") or _origin_repo(root) or f"LegendaryLionMan/{slug}"
    return {"name": str(state.get("name") or TEMPLATE_NAME), "slug": slug, "package": package, "repo": repo}


def _origin_repo(root: Path) -> str | None:
    try:
        url = subprocess.run(
            ["git", "remote", "get-url", "origin"], cwd=root, capture_output=True, text=True, timeout=10
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    return match.group(1) if match else None


def identity_replacements(identity: dict[str, str]) -> list[tuple[str, str]]:
    """The renames of tools/bootstrap.py, in the same order."""
    slug, package = identity["slug"], identity["package"]
    pairs = [
        (DEFAULT_REPO, identity["repo"]),
        (DEFAULT_REPO.split("/", 1)[1], slug),
        (TEMPLATE_PACKAGE.upper(), package.upper()),
        (TEMPLATE_PACKAGE, package),
        (TEMPLATE_SLUG, slug),
        (TEMPLATE_NAME, identity["name"]),
    ]
    return [(old, new) for old, new in pairs if old != new]


def map_path(rel_path: str, identity: dict[str, str]) -> str:
    """Map a boilerplate path to the derived project (``src/webapp_starter/`` -> ``src/<package>/``)."""
    prefix = f"src/{TEMPLATE_PACKAGE}/"
    if rel_path.startswith(prefix):
        return f"src/{identity['package']}/" + rel_path[len(prefix):]
    return rel_path


def canonical_path(rel_path: str, identity: dict[str, str] | None) -> str:
    """Inverse of ``map_path``: a derived project's path as the boilerplate names it (for the manifest)."""
    if identity:
        prefix = f"src/{identity['package']}/"
        if rel_path.startswith(prefix):
            return f"src/{TEMPLATE_PACKAGE}/" + rel_path[len(prefix):]
    return rel_path


def rename_text(text: str, pairs: list[tuple[str, str]]) -> str:
    for old, new in pairs:
        text = text.replace(old, new)
    return text


# --------------------------------------------------------------------------- remote


def _remote_url(repo: str, remote_url: str | None = None) -> str:
    return remote_url or f"https://github.com/{repo}.git"


def _git(root: Path, *args: str, check: bool = True, binary: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=not binary, check=check, timeout=120
    )


def _highest_tag_from_ls_remote(url: str) -> dict[str, str] | None:
    try:
        proc = subprocess.run(
            ["git", "ls-remote", "--tags", "--refs", url], capture_output=True, text=True, timeout=20, check=True
        )
    except (OSError, subprocess.SubprocessError):
        return None
    best: tuple[tuple[int, int, int], str, str] | None = None
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) < 2 or not parts[1].startswith("refs/tags/"):
            continue
        try:
            ver = parse_semver(parts[1].removeprefix("refs/tags/"))
        except ValueError:
            continue
        if best is None or ver > best[0]:
            best = (ver, f"{ver[0]}.{ver[1]}.{ver[2]}", parts[0])
    if best is None:
        return None
    return {"version": best[1], "tag": f"v{best[1]}", "revision": best[2], "source": "git-ls-remote"}


def resolve_latest_release(repo: str = DEFAULT_REPO, *, offline: bool = False, remote_url: str | None = None) -> dict[str, str] | None:
    """Latest SemVer release of the boilerplate (``gh release view``, else ``git ls-remote --tags``)."""
    if offline:
        return None
    if remote_url:
        return _highest_tag_from_ls_remote(remote_url)
    try:
        proc = subprocess.run(
            ["gh", "release", "view", "--repo", repo, "--json", "tagName,url,publishedAt"],
            capture_output=True, text=True, timeout=20, check=True,
        )
        data = json.loads(proc.stdout)
        tag = str(data.get("tagName", "")).strip()
        if tag:
            return {
                "version": normalize_version(tag),
                "tag": tag,
                "url": str(data.get("url", "")),
                "published_at": str(data.get("publishedAt", "")),
                "source": "gh-release",
            }
    except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError):
        pass
    return _highest_tag_from_ls_remote(_remote_url(repo))


def fetch_boilerplate(root: Path, repo: str = DEFAULT_REPO, *, remote_url: str | None = None) -> None:
    """Fetch upstream tags and main into ``refs/boilerplate/*`` (never into the project's own tags)."""
    _git(
        root, "fetch", "--quiet", "--no-tags", _remote_url(repo, remote_url),
        f"+refs/tags/v*:{TAG_NAMESPACE}/v*", f"+refs/heads/main:{MAIN_REF}",
    )


def _verify_commit(root: Path, ref: str) -> bool:
    return _git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False).returncode == 0


def _show(root: Path, ref: str, path: str) -> bytes | None:
    proc = _git(root, "show", f"{ref}:{path}", check=False, binary=True)
    return proc.stdout if proc.returncode == 0 else None


# --------------------------------------------------------------------------- version / adopt


def get_version_info(root: Path, *, offline: bool = False, remote_url: str | None = None) -> dict[str, Any]:
    root = Path(root).resolve()
    state = _read_status(root)
    kind = state.get("kind")
    if kind == "template":
        lineage = {"repo": DEFAULT_REPO, "version": _self_version(root), "revision": None, "synced_at": None}
        if (root / ".git").exists():
            lineage["revision"] = _git(root, "rev-parse", "HEAD", check=False).stdout.strip() or None
    else:
        lineage = read_lineage(state) or {"repo": DEFAULT_REPO, "version": None, "revision": state.get("template_revision"), "synced_at": None}

    latest = resolve_latest_release(DEFAULT_REPO, offline=offline, remote_url=remote_url)
    status = "offline" if offline else _status_for(lineage["version"], latest["version"] if latest else None)
    hint = None
    if status == "untracked":
        hint = "No boilerplate lineage recorded; run `python tools/boilerplate_upgrade.py adopt --version <X.Y.Z>`."
    if kind != "template" and lineage.get("verified") is False:
        status = "unverified" if not offline else status
        hint = ((hint + " ") if hint else "") + (
            "The boilerplate commit this project matches is not proven; run "
            "`python tools/boilerplate_upgrade.py verify` (or `adopt --version X.Y.Z --revision <sha>`)."
        )
    if kind != "template" and lineage.get("pending"):
        pending = lineage["pending"]
        status = "partial" if not offline else status
        hint = ((hint + " ") if hint else "") + (
            f"`upgrade --apply --managed-only` to v{pending.get('version')} left {len(pending.get('paths', []))} merge "
            "file(s) pending; run `upgrade --apply` (without --managed-only) to finish."
        )
    raw_block = state.get("boilerplate")
    if kind != "template" and raw_block is not None and not (
        isinstance(raw_block, dict) and {"repo", "version", "revision", "synced_at"} <= raw_block.keys()
    ):
        hint = (hint + " " if hint else "") + "Lineage uses a non-standard shape; `adopt` rewrites it in the standard form."
    return {
        "kind": kind,
        "project_name": state.get("name") or state.get("nome") or state.get("project"),
        "boilerplate_repo": DEFAULT_REPO,
        "current_version": lineage["version"],
        "current_revision": lineage["revision"],
        "synced_at": lineage["synced_at"],
        "verified": lineage.get("verified"),
        "pending": lineage.get("pending"),
        "latest_version": latest["version"] if latest else None,
        "latest_source": latest.get("source") if latest else None,
        "status": status,
        "hint": hint,
    }


def adopt_boilerplate(root: Path, version: str, *, revision: str | None = None, remote_url: str | None = None) -> dict[str, Any]:
    """Record the starting lineage of a project created before lineage tracking."""
    root = Path(root).resolve()
    state = _read_status(root)
    if state.get("kind") == "template":
        raise ValueError("adopt applies to project checkouts, not to the boilerplate itself.")
    norm = normalize_version(version)
    resolved = (revision or "").strip() or None
    if not resolved:
        try:
            out = subprocess.run(
                ["git", "ls-remote", "--tags", _remote_url(DEFAULT_REPO, remote_url), f"refs/tags/v{norm}", f"refs/tags/v{norm}^{{}}"],
                capture_output=True, text=True, timeout=20, check=True,
            ).stdout
            refs = dict(reversed(line.split("\t", 1)) for line in out.splitlines() if "\t" in line)
            resolved = refs.get(f"refs/tags/v{norm}^{{}}") or refs.get(f"refs/tags/v{norm}")
        except (OSError, subprocess.SubprocessError):
            resolved = None
    if not resolved or not _SHA_RE.fullmatch(resolved):
        raise ValueError(f"Could not resolve the commit of v{norm}; pass --revision <full-sha>.")
    state.setdefault("kind", "project")
    write_lineage(state, {"version": norm, "revision": resolved, "verified": True})
    _write_status(root, state)
    return read_lineage(state) or {}


# --------------------------------------------------------------------------- changelog


def parse_changelog_between(text: str, from_version: str | None, to_version: str | None = None) -> list[dict[str, Any]]:
    """Release sections newer than ``from_version`` and not newer than ``to_version`` (newest first)."""
    matches = list(_CHANGELOG_HEADING_RE.finditer(text))
    entries: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        ver = normalize_version(match.group(1))
        if from_version and compare_semver(ver, from_version) <= 0:
            continue
        if to_version and compare_semver(ver, to_version) > 0:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end].strip()
        notes = _UPGRADE_NOTES_RE.search(body)
        entries.append({
            "version": ver,
            "date": match.group(2) or "",
            "body": body,
            "upgrade_notes": notes.group(1).strip() if notes else "",
        })
    return entries


# --------------------------------------------------------------------------- upgrade


def _resolve_refs(
    root: Path,
    info: dict[str, Any],
    *,
    to_version: str | None,
    remote_url: str | None,
    from_version: str | None = None,
) -> tuple[str, str, str | None, str]:
    """(from_ref, to_ref, from_version, target).

    ``from_version`` re-plans from an explicit older release: use it to recover a lineage
    that claims more than was applied (e.g. an old `--managed-only` run that advanced it).
    """
    fetch_boilerplate(root, remote_url=remote_url)
    if to_version:
        target = normalize_version(to_version)
    else:
        latest = resolve_latest_release(DEFAULT_REPO, remote_url=remote_url)
        if latest:
            target = latest["version"]
        else:
            tags = _git(root, "for-each-ref", "--format=%(refname:strip=3)", TAG_NAMESPACE, check=False).stdout.split()
            versions = sorted((parse_semver(t), normalize_version(t)) for t in tags if _SEMVER_RE.fullmatch(t))
            if not versions:
                raise ValueError("Could not resolve a target boilerplate version.")
            target = versions[-1][1]
    to_ref = f"{TAG_NAMESPACE}/v{target}"
    if not _verify_commit(root, to_ref):
        raise ValueError(f"Boilerplate tag v{target} not found upstream.")

    if from_version:
        from_version = normalize_version(from_version)
        from_ref = f"{TAG_NAMESPACE}/v{from_version}"
        if not _verify_commit(root, from_ref):
            raise ValueError(f"Boilerplate tag v{from_version} (--from) not found upstream.")
        return from_ref, to_ref, from_version, target

    from_version, from_rev = info.get("current_version"), info.get("current_revision")
    from_ref = None
    if from_rev and _verify_commit(root, from_rev):
        from_ref = from_rev
    elif from_version and _verify_commit(root, f"{TAG_NAMESPACE}/v{from_version}"):
        from_ref = f"{TAG_NAMESPACE}/v{from_version}"
    if not from_ref:
        raise ValueError(
            "Cannot locate the recorded boilerplate revision; run "
            "`python tools/boilerplate_upgrade.py adopt --version <X.Y.Z>` first."
        )
    return from_ref, to_ref, from_version, target


def upgrade_check(
    root: Path, *, to_version: str | None = None, remote_url: str | None = None, from_version: str | None = None,
) -> dict[str, Any]:
    root = Path(root).resolve()
    info = get_version_info(root, remote_url=remote_url)
    _from_ref, to_ref, from_version, target = _resolve_refs(
        root, info, to_version=to_version, remote_url=remote_url, from_version=from_version,
    )
    changelog = (_show(root, to_ref, "CHANGELOG.md") or b"").decode("utf-8", errors="replace")
    return {
        "from_version": from_version,
        "to_version": target,
        "verified": info.get("verified"),
        "pending": info.get("pending"),
        "hint": info.get("hint"),
        "entries": parse_changelog_between(changelog, from_version, target),
    }


def upgrade_plan(
    root: Path, *, to_version: str | None = None, remote_url: str | None = None, from_version: str | None = None,
) -> dict[str, Any]:
    root = Path(root).resolve()
    state = _read_status(root)
    info = get_version_info(root, remote_url=remote_url)
    from_ref, to_ref, from_version, target = _resolve_refs(
        root, info, to_version=to_version, remote_url=remote_url, from_version=from_version,
    )
    manifest = json.loads((_show(root, to_ref, MANIFEST_PATH) or b"null").decode("utf-8")) or load_manifest(root)
    identity = project_identity(root, state)
    raw = _git(root, "diff", "--name-status", "--no-renames", from_ref, to_ref).stdout
    grouped: dict[str, list[dict[str, str]]] = {"managed": [], "merge": [], "project_owned": [], "unclassified": []}
    for line in raw.splitlines():
        if not line.strip():
            continue
        status, _, path = line.partition("\t")
        grouped[classify_path(path, manifest)].append(
            {"status": status.strip(), "path": path, "local_path": map_path(path, identity)}
        )
    changelog = (_show(root, to_ref, "CHANGELOG.md") or b"").decode("utf-8", errors="replace")
    return {
        "from_ref": from_ref,
        "to_ref": to_ref,
        "verified": info.get("verified"),
        "pending": info.get("pending"),
        "from_version": from_version,
        "to_version": target,
        "identity": identity,
        "manifest": manifest,
        "changes": grouped,
        "changelog_entries": parse_changelog_between(changelog, from_version, target),
    }


def _decode(data: bytes | None) -> str | None:
    if data is None:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _merge_text(ours: str, base: str, theirs: str) -> tuple[str, bool]:
    """3-way merge with ``git merge-file``; returns (merged text, had_conflicts)."""
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for name, text in (("ours", ours), ("base", base), ("theirs", theirs)):
            path = Path(tmp) / name
            path.write_bytes(text.encode("utf-8"))
            files.append(str(path))
        proc = subprocess.run(
            ["git", "merge-file", "-p", "-L", "project", "-L", "boilerplate-base", "-L", "boilerplate-new", *files],
            capture_output=True, timeout=60,
        )
        if proc.returncode < 0 or proc.returncode > 127:
            raise ValueError(f"git merge-file failed: {proc.stderr.decode(errors='replace')}")
        return proc.stdout.decode("utf-8"), proc.returncode > 0


def _apply_file(root: Path, item: dict[str, str], plan: dict[str, Any], pairs: list[tuple[str, str]]) -> str:
    """Bring one upstream change into the project. Returns applied, unchanged, conflict or kept-local."""
    path, local_rel = item["path"], item["local_path"]
    keep_names = is_upstream_reference(path, plan["manifest"])
    base_raw = _show(root, plan["from_ref"], path)
    new_raw = _show(root, plan["to_ref"], path)
    local_path = root / local_rel
    ours_raw = local_path.read_bytes() if local_path.is_file() else None

    # Match the checkout's line endings (core.autocrlf), so an LF upstream blob never
    # looks changed on every line against a CRLF working copy.
    crlf = ours_raw is not None and b"\r\n" in ours_raw

    def renamed(raw: bytes | None) -> bytes | None:
        text = _decode(raw)
        if raw is None or text is None:
            return raw
        if not keep_names:
            text = rename_text(text, pairs)
        if crlf:
            text = text.replace("\r\n", "\n").replace("\n", "\r\n")
        return text.encode("utf-8")

    base, new = renamed(base_raw), renamed(new_raw)
    if new is None:  # removed upstream
        if ours_raw is None:
            return "unchanged"
        if ours_raw == base:
            local_path.unlink()
            return "applied"
        return "kept-local"
    if ours_raw == new:
        return "unchanged"
    if ours_raw is None:
        if base is not None and plan.get("respect_local_deletes", True):
            return "kept-local"  # the project deleted this file on purpose
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_bytes(new)
        return "applied"
    if base is not None and ours_raw == base:
        local_path.write_bytes(new)
        return "applied"
    ours_text, base_text, new_text = _decode(ours_raw), _decode(base) if base is not None else "", _decode(new)
    if ours_text is None or base_text is None or new_text is None:
        return "conflict"  # binary changed on both sides: keep the project's file
    merged, conflicted = _merge_text(ours_text, base_text, new_text)
    local_path.write_bytes(merged.encode("utf-8"))
    return "conflict" if conflicted else "applied"


def _managed_paths(root: Path, ref: str, manifest: dict[str, Any]) -> set[str]:
    listed = _git(root, "ls-tree", "-r", "--name-only", ref).stdout.splitlines()
    return {path for path in listed if classify_path(path, manifest) == "managed"}


def _managed_mismatches(
    root: Path, ref: str, manifest: dict[str, Any], identity: dict[str, str], known: set[str] | None = None,
) -> tuple[list[str], list[str]]:
    """(differing, missing) managed files of the project against the upstream commit ``ref``.

    ``known`` widens the comparison to managed paths of other candidate commits: a file the
    project has but ``ref`` lacks then counts as differing (the project is past ``ref``).
    """
    pairs = identity_replacements(identity)
    upstream_paths = _managed_paths(root, ref, manifest)
    differing: list[str] = []
    missing: list[str] = []
    for path in sorted(upstream_paths | (known or set())):
        local = root / map_path(path, identity)
        if path not in upstream_paths:
            if local.is_file():
                differing.append(map_path(path, identity))
            continue
        if not local.is_file():
            missing.append(map_path(path, identity))
            continue
        theirs_raw = _show(root, ref, path)
        theirs, ours = _decode(theirs_raw), _decode(local.read_bytes())
        if theirs is None or ours is None:
            if theirs_raw != local.read_bytes():
                differing.append(map_path(path, identity))
            continue
        if not is_upstream_reference(path, manifest):
            theirs = rename_text(theirs, pairs)
        if theirs.replace("\r\n", "\n") != ours.replace("\r\n", "\n"):
            differing.append(map_path(path, identity))
    return differing, missing


def verify_baseline(
    root: Path, *, revision: str | None = None, write: bool = False, remote_url: str | None = None, limit: int = 50,
) -> dict[str, Any]:
    """Find the upstream commit whose managed files match this project, and optionally record it.

    Candidates are the commits from the recorded version's tag up to the next release (oldest
    first), or the one ``revision`` given. Files the project deleted are listed but do not
    count against a match. Nothing is written unless ``write`` and a candidate matches.
    """
    root = Path(root).resolve()
    state = _read_status(root)
    if state.get("kind") == "template":
        raise ValueError("verify applies to project checkouts, not to the boilerplate itself.")
    lineage = read_lineage(state) or {}
    version = lineage.get("version")
    fetch_boilerplate(root, remote_url=remote_url)
    identity = project_identity(root, state)
    if revision:
        if not _verify_commit(root, revision):
            raise ValueError(f"Commit {revision} is not part of the boilerplate's history.")
        candidates = [_git(root, "rev-parse", f"{revision}^{{commit}}").stdout.strip()]
    else:
        if not version:
            raise ValueError("No boilerplate version recorded; run `adopt --version X.Y.Z` first.")
        tag = f"{TAG_NAMESPACE}/v{version}"
        if not _verify_commit(root, tag):
            raise ValueError(f"Boilerplate tag v{version} not found upstream.")
        tags = _git(root, "for-each-ref", "--format=%(refname:strip=3)", TAG_NAMESPACE, check=False).stdout.split()
        newer = sorted(
            (parse_semver(t), t) for t in tags if _SEMVER_RE.fullmatch(t) and compare_semver(normalize_version(t), version) > 0
        )
        end = f"{TAG_NAMESPACE}/{newer[0][1]}" if newer else MAIN_REF
        later = _git(root, "rev-list", "--first-parent", "--reverse", f"{tag}..{end}", check=False).stdout.split()
        candidates = [_git(root, "rev-parse", f"{tag}^{{commit}}").stdout.strip(), *later][:limit]

    manifest = load_manifest(root)
    known = set().union(*(_managed_paths(root, sha, manifest) for sha in candidates)) if candidates else set()
    checked: list[dict[str, Any]] = []
    matched = None
    for sha in candidates:
        differing, missing = _managed_mismatches(root, sha, manifest, identity, known)
        checked.append({"revision": sha, "differing": differing, "missing": missing})
        if not differing:
            matched = sha
            break
    written = False
    if matched and write:
        write_lineage(state, {**lineage, "version": version or lineage.get("version"), "revision": matched, "verified": True})
        _write_status(root, state)
        written = True
    best = min(checked, key=lambda c: len(c["differing"])) if checked else None
    return {
        "version": version,
        "matched_revision": matched,
        "written": written,
        "candidates_checked": len(checked),
        "closest": None if matched else best,
        "missing_locally": checked[-1]["missing"] if matched and checked else [],
    }


def upgrade_apply(
    root: Path,
    *,
    to_version: str | None = None,
    branch: str | None = None,
    remote_url: str | None = None,
    managed_only: bool = False,
    from_version: str | None = None,
) -> dict[str, Any]:
    root = Path(root).resolve()
    if _git(root, "status", "--porcelain").stdout.strip():
        raise ValueError("Commit or stash local changes before running `upgrade --apply`.")
    plan = upgrade_plan(root, to_version=to_version, remote_url=remote_url, from_version=from_version)
    if plan.get("verified") is False and not from_version:
        raise ValueError(
            "The boilerplate commit this project started from is not verified, so a 3-way merge could "
            "overwrite local work. Run `python tools/boilerplate_upgrade.py verify` first (or "
            "`adopt --version X.Y.Z --revision <sha>`, or pass --from X.Y.Z to choose the baseline yourself)."
        )
    target = plan["to_version"]
    target_rev = _git(root, "rev-parse", f"{plan['to_ref']}^{{commit}}").stdout.strip()

    branch_name = branch or f"chore/boilerplate-upgrade-v{target}"
    if _git(root, "branch", "--show-current").stdout.strip() != branch_name:
        _git(root, "switch", "-c", branch_name)

    pairs = identity_replacements(plan["identity"])
    categories = ["managed"] if managed_only else ["managed", "merge"]
    results: dict[str, list[str]] = {"applied": [], "unchanged": [], "conflict": [], "kept-local": []}
    for category in categories:
        for item in plan["changes"][category]:
            results[_apply_file(root, item, plan, pairs)].append(item["local_path"])

    pending_paths = [item["local_path"] for item in plan["changes"]["merge"]] if managed_only else []
    state = _read_status(root)
    if not results["conflict"] and state.get("kind") != "template":
        current = read_lineage(state) or {}
        if pending_paths:
            # Managed files only: the merge files of this release are still owed, so the
            # recorded version stays at the baseline and the remaining work is written down.
            baseline = dict(current)
            if from_version:
                # --from replaces an overstated lineage: record the chosen baseline, so the
                # later plain full apply plans the owed merge files from there.
                from_ref = f"{TAG_NAMESPACE}/v{plan['from_version']}"
                baseline.update({
                    "version": plan["from_version"],
                    "revision": _git(root, "rev-parse", f"{from_ref}^{{commit}}").stdout.strip() or None,
                    "verified": True,
                })
            write_lineage(state, {
                **baseline,
                "pending": {"version": target, "revision": target_rev, "paths": pending_paths},
            })
        else:
            write_lineage(state, {
                "version": target, "revision": target_rev, "verified": True,
                "source_revision": current.get("source_revision"),
            })
        _write_status(root, state)
    return {
        "branch": branch_name,
        "from_version": plan["from_version"],
        "to_version": target,
        "target_revision": target_rev,
        **results,
        "pending_merge": pending_paths,
        "skipped_project_owned": [i["local_path"] for i in plan["changes"]["project_owned"]],
        "skipped_unclassified": [i["local_path"] for i in plan["changes"]["unclassified"]],
        "changelog_entries": plan["changelog_entries"],
    }


# --------------------------------------------------------------------------- registry


def load_siblings(root: Path = REPO_ROOT) -> dict[str, Any]:
    path = Path(root) / SIBLINGS_PATH
    if not path.is_file():
        return {"schema_version": 1, "boilerplate_repo": DEFAULT_REPO, "siblings": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    for entry in data.get("siblings", []):
        for key in ("repo", "title", "relation", "branch", "summary"):
            if not entry.get(key):
                raise ValueError(f"{SIBLINGS_PATH}: sibling {entry!r} is missing '{key}'.")
        if entry["relation"] not in ("derived", "adopted"):
            raise ValueError(f"{SIBLINGS_PATH}: relation must be 'derived' or 'adopted' ({entry['repo']}).")
    return data


def _banner_url(entry: dict[str, Any]) -> str | None:
    if not entry.get("banner"):
        return None
    return f"https://raw.githubusercontent.com/{entry['repo']}/{entry['branch']}/{urllib.parse.quote(entry['banner'])}"


def _relation_label(entry: dict[str, Any]) -> str:
    if entry["relation"] == "derived" and entry.get("created_from"):
        return f"<code>boilerplate v{normalize_version(entry['created_from'])}</code>"
    return "<code>adopted</code> (reference, no lineage yet)"


def render_readme_section(data: dict[str, Any]) -> str:
    rows = []
    for entry in data["siblings"]:
        url = f"https://github.com/{entry['repo']}"
        banner = _banner_url(entry)
        image = (
            f'      <a href="{url}">\n        <img src="{banner}" alt="{entry["title"]} banner" width="420">\n      </a>'
            if banner else f'      <a href="{url}"><strong>{entry["title"]}</strong></a>'
        )
        demo = f' · <a href="{entry["homepage"]}">live demo</a>' if entry.get("homepage") else ""
        rows.append(
            "  <tr>\n"
            f'    <td width="440" align="center" valign="middle">\n{image}\n    </td>\n'
            '    <td valign="middle">\n'
            f'      <p><strong><a href="{url}">{entry["title"]}</a></strong> — {_relation_label(entry)}{demo}</p>\n'
            f'      <p>{entry["summary"]}</p>\n'
            "    </td>\n"
            "  </tr>"
        )
    intro = (
        "Public repositories built with or adopted into this boilerplate (registry: "
        "[`04. Documentation/PROJECTS.md`](04.%20Documentation/PROJECTS.md); private repositories are "
        "listed only with the owner's opt-in):"
    )
    return f"{intro}\n\n<table>\n" + "\n".join(rows) + "\n</table>"


def render_projects_table(data: dict[str, Any]) -> str:
    lines = [
        "| Project | Repository | Relation | Created From | Live Demo | Banner |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for entry in data["siblings"]:
        created = f"`v{normalize_version(entry['created_from'])}`" if entry.get("created_from") else "No lineage yet"
        demo = f"[Pages]({entry['homepage']})" if entry.get("homepage") else "—"
        banner = _banner_url(entry)
        banner_cell = f"![{entry['title']} banner]({banner})" if banner else "—"
        lines.append(
            f"| **{entry['title']}** | [{entry['repo']}](https://github.com/{entry['repo']}) | "
            f"`{entry['relation']}` | {created} | {demo} | {banner_cell} |"
        )
    return "\n".join(lines)


def _replace_between(text: str, markers: tuple[str, str], body: str) -> str:
    start, end = markers
    if start not in text or end not in text:
        raise ValueError(f"Missing markers {start} … {end}")
    head, rest = text.split(start, 1)
    _old, tail = rest.split(end, 1)
    return f"{head}{start}\n{body}\n{end}{tail}"


def registry_targets(root: Path = REPO_ROOT) -> dict[Path, str]:
    """README.md and PROJECTS.md as they should read for the current tools/siblings.json."""
    root = Path(root)
    data = load_siblings(root)
    targets: dict[Path, str] = {}
    readme = root / "README.md"
    if readme.is_file() and README_MARKERS[0] in readme.read_text(encoding="utf-8"):
        targets[readme] = _replace_between(readme.read_text(encoding="utf-8"), README_MARKERS, render_readme_section(data))
    projects = root / PROJECTS_DOC
    if projects.is_file() and PROJECTS_MARKERS[0] in projects.read_text(encoding="utf-8"):
        targets[projects] = _replace_between(projects.read_text(encoding="utf-8"), PROJECTS_MARKERS, render_projects_table(data))
    return targets


# --------------------------------------------------------------------------- related repos


def render_related_section(data: dict[str, Any], repo: str) -> str:
    """Body of the 'Related repos' block of one sibling README: the boilerplate and the other siblings."""
    entry = next((e for e in data["siblings"] if e["repo"].lower() == repo.lower()), None)
    if entry is None:
        raise ValueError(f"{SIBLINGS_PATH}: '{repo}' is not a registered sibling.")
    boilerplate = data.get("boilerplate_repo") or DEFAULT_REPO
    if entry["relation"] == "derived" and entry.get("created_from"):
        origin = f"created from boilerplate `v{normalize_version(entry['created_from'])}`"
    else:
        origin = "adopted into the boilerplate family as a reference project"
    lines = [
        f"This project is {origin}.",
        "",
        "| Repository | What it is |",
        "| :--- | :--- |",
        f"| [**{BOILERPLATE_TITLE}**](https://github.com/{boilerplate}) | {BOILERPLATE_SUMMARY} |",
    ]
    for other in data["siblings"]:
        if other["repo"].lower() != entry["repo"].lower():
            lines.append(f"| [{other['title']}](https://github.com/{other['repo']}) | {other['summary']} |")
    return "\n".join(lines)


def apply_related_section(text: str, body: str) -> str:
    """README text with the 'Related repos' block current: replaced in place, or appended once at the end."""
    if RELATED_MARKERS[0] in text and RELATED_MARKERS[1] in text:
        return _replace_between(text, RELATED_MARKERS, body)
    head = text if text.endswith("\n") else text + "\n"
    return f"{head}\n---\n\n{RELATED_HEADING}\n\n{RELATED_MARKERS[0]}\n{body}\n{RELATED_MARKERS[1]}\n"


def related_status(registry: dict[str, Any], repo: str, readme: str | None) -> str:
    """'ok', 'stale', 'missing' or 'unknown' for the 'Related repos' block of a sibling README."""
    if readme is None:
        return "unknown"
    if RELATED_MARKERS[0] not in readme or RELATED_MARKERS[1] not in readme:
        return "missing"
    current = readme.split(RELATED_MARKERS[0], 1)[1].split(RELATED_MARKERS[1], 1)[0].strip("\n")
    return "ok" if current == render_related_section(registry, repo) else "stale"


def related_target(root: Path, repo: str, directory: Path) -> tuple[Path, str, str]:
    """README.md of a sibling checkout as it should read for the current registry, with its newline style."""
    directory = Path(directory).resolve()
    if directory == Path(root).resolve():
        raise ValueError("The boilerplate README shows the sibling showcase; run `related` for a sibling checkout.")
    readme = directory / "README.md"
    if not readme.is_file():
        raise ValueError(f"No README.md in {directory}")
    raw = readme.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    body = render_related_section(load_siblings(root), repo)
    expected = apply_related_section(raw.decode("utf-8").replace("\r\n", "\n"), body)
    return readme, expected, newline


# --------------------------------------------------------------------------- fleet


def _gh_json(args: list[str]) -> Any:
    # gh writes UTF-8; the platform codepage (cp1252 on Windows) fails on non-ASCII text.
    proc = subprocess.run(
        ["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=True,
    )
    return json.loads(proc.stdout or "null")


def _gh_ok(endpoint: str) -> bool:
    try:
        subprocess.run(["gh", "api", endpoint], capture_output=True, timeout=20, check=True)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def _gh_status_json(repo: str, branch: str) -> dict[str, Any] | None:
    try:
        payload = _gh_json(["api", f"repos/{repo}/contents/{STATUS_FILE}?ref={branch}"])
        data = json.loads(base64.b64decode(payload["content"]).decode("utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, json.JSONDecodeError):
        return None


def _gh_text(repo: str, branch: str, path: str) -> str | None:
    try:
        payload = _gh_json(["api", f"repos/{repo}/contents/{path}?ref={branch}"])
        return base64.b64decode(payload["content"]).decode("utf-8")
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def _gh_quiet(args: list[str], default: Any) -> Any:
    try:
        return _gh_json(args)
    except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError):
        return default


def _security_posture(repo: str, runs: list[dict[str, Any]], commits: list[str]) -> dict[str, Any]:
    """Collect live GitHub Security Center posture for ``repo`` without guessing unreadable fields."""
    repo_meta = _gh_quiet(["api", f"repos/{repo}"], None)
    sec_analysis = (repo_meta or {}).get("security_and_analysis") if isinstance(repo_meta, dict) else None
    push_prot = None
    secret_scan = None
    if isinstance(sec_analysis, dict):
        pp_raw = (sec_analysis.get("secret_scanning_push_protection") or {}).get("status")
        ss_raw = (sec_analysis.get("secret_scanning") or {}).get("status")
        push_prot = (pp_raw == "enabled") if pp_raw is not None else None
        secret_scan = (ss_raw == "enabled") if ss_raw is not None else None

    dep_alerts = _gh_quiet(["api", f"repos/{repo}/dependabot/alerts?state=open&per_page=100"], None)
    codeql_alerts = _gh_quiet(["api", f"repos/{repo}/code-scanning/alerts?state=open&per_page=100"], None)
    secret_alerts = _gh_quiet(["api", f"repos/{repo}/secret-scanning/alerts?state=open&per_page=100"], None)
    dep_count = len(dep_alerts) if isinstance(dep_alerts, list) else None
    codeql_count = len(codeql_alerts) if isinstance(codeql_alerts, list) else None
    secret_count = len(secret_alerts) if isinstance(secret_alerts, list) else None
    sec_gate = ci_health(runs, "Security Scan", commits) if commits else "unknown"
    return {
        "security_gate": sec_gate,
        "push_protection": push_prot,
        "secret_scanning": secret_scan,
        "dependabot_alerts": dep_count,
        "codeql_alerts": codeql_count,
        "secret_alerts": secret_count,
    }


def enable_repo_security(repo: str) -> dict[str, Any]:
    """Enable Dependabot alerts, automated fixes, secret scanning, push protection, and CodeQL default setup."""
    results: dict[str, Any] = {"repo": repo}
    actions: list[tuple[str, list[str]]] = [
        ("vulnerability_alerts", ["gh", "api", "-X", "PUT", f"repos/{repo}/vulnerability-alerts"]),
        ("automated_security_fixes", ["gh", "api", "-X", "PUT", f"repos/{repo}/automated-security-fixes"]),
        (
            "secret_scanning_and_push_protection",
            [
                "gh", "api", "-X", "PATCH", f"repos/{repo}",
                "-F", "security_and_analysis[secret_scanning][status]=enabled",
                "-F", "security_and_analysis[secret_scanning_push_protection][status]=enabled",
            ],
        ),
        (
            "codeql_default_setup",
            ["gh", "api", "-X", "PATCH", f"repos/{repo}/code-scanning/default-setup", "-f", "state=configured"],
        ),
    ]
    for label, cmd in actions:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            results[label] = "enabled" if proc.returncode == 0 else f"warning ({proc.stderr.strip()[:120]})"
        except (OSError, subprocess.SubprocessError) as exc:
            results[label] = f"warning ({exc})"
    return results


def collect_fleet_status(root: Path = REPO_ROOT, *, discover: bool = False, owner: str = "LegendaryLionMan") -> dict[str, Any]:
    """Live lineage, release, CI and repository-setting status of every registered sibling."""
    latest = resolve_latest_release(DEFAULT_REPO)
    latest_version = latest["version"] if latest else None
    registry = load_siblings(root)
    rows: list[dict[str, Any]] = []
    for entry in registry["siblings"]:
        repo, branch = entry["repo"], entry["branch"]
        fetched = _gh_status_json(repo, branch)
        state = fetched or {}
        lineage = read_lineage(state) if state else None
        recorded = lineage["version"] if lineage else None
        status = _status_for(recorded, latest_version)
        if fetched is None and not _gh_ok(f"repos/{repo}"):
            status = "unavailable"  # never reported as clean: the repository could not be read
        elif status == "untracked" and entry["relation"] == "adopted":
            status = "adopted"
        elif lineage and lineage.get("verified") is False:
            status = "unverified"
        elif lineage and lineage.get("pending"):
            status = "partial"
        releases = _gh_quiet(["release", "list", "--repo", repo, "--limit", "1", "--json", "tagName"], [])
        commits = _ci_commits(repo, branch)  # fetched once: the runs are read for exactly these commits
        runs = _ci_runs(repo, commits)
        ci = ci_health(runs, entry.get("ci_workflow", "CI"), commits)
        sec = _security_posture(repo, runs, commits)
        prs = _gh_quiet(["pr", "list", "--repo", repo, "--state", "open", "--json", "number"], [])
        rows.append({
            "name": repo.split("/", 1)[1],
            "repo": repo,
            "relation": entry["relation"],
            "app_release": releases[0]["tagName"] if releases else "-",
            "boilerplate_version": recorded or "-",
            "boilerplate_revision": (lineage["revision"] or "-")[:7] if lineage and lineage.get("revision") else "-",
            "lineage_standard": isinstance(state.get("boilerplate"), dict),
            "status": status,
            "ci_workflow": entry.get("ci_workflow", "CI"),
            "ci": ci,
            "last_ci": f"{entry.get('ci_workflow', 'CI')}: {ci}",
            "open_prs": len(prs),
            "main_protected": _gh_ok(f"repos/{repo}/branches/{branch}/protection"),
            "pages": _gh_ok(f"repos/{repo}/pages"),
            "related_repos": related_status(registry, repo, _gh_text(repo, branch, "README.md")),
            **sec,
        })
    report: dict[str, Any] = {"latest_boilerplate_version": latest_version, "repos": rows}
    if discover:
        report["unregistered"] = discover_unregistered(registry, owner=owner)
    return report


def discover_unregistered(registry: dict[str, Any], *, owner: str = "LegendaryLionMan") -> list[str]:
    """Public repos of ``owner`` whose project-status.json names this boilerplate but are not registered."""
    known = {e["repo"].lower() for e in registry["siblings"]} | {DEFAULT_REPO.lower()}
    repos = _gh_quiet(["repo", "list", owner, "--limit", "200", "--visibility", "public", "--no-archived",
                       "--json", "nameWithOwner,defaultBranchRef"], [])
    found = []
    for repo in repos:
        slug = repo["nameWithOwner"]
        if slug.lower() in known:
            continue
        branch = (repo.get("defaultBranchRef") or {}).get("name") or "main"
        state = _gh_status_json(slug, branch)
        if state and read_lineage(state):
            found.append(slug)
    return found


CI_STATES = ("verified", "failed", "pending", "unknown")


def _ci_commits(repo: str, branch: str) -> list[str]:
    """The default branch's head commit, then the head commits of the pull requests merged into it.

    Under release on merge the head is a release merge made with GITHUB_TOKEN, which starts no
    workflow; its pull request ran the checks on a commit with the same tree (branches must be
    up to date), so that run speaks for the head.
    """
    head = (_gh_quiet(["api", f"repos/{repo}/commits/{branch}"], {}) or {}).get("sha")
    if not head:
        return []
    pulls = _gh_quiet(["api", f"repos/{repo}/commits/{head}/pulls"], []) or []
    return [head, *[pr["head"]["sha"] for pr in pulls if pr.get("merged_at") and (pr.get("head") or {}).get("sha")]]


def _ci_runs(repo: str, commits: list[str]) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for sha in commits:
        runs += _gh_quiet(
            ["run", "list", "--repo", repo, "--commit", sha, "--limit", "30",
             "--json", "workflowName,conclusion,status,headSha,event"], [],
        ) or []
    return runs


def ci_health(runs: list[dict[str, Any]], workflow: str, commits: list[str]) -> str:
    """CI state of the default branch for the sibling's own CI workflow.

    ``commits`` is the head commit followed by the commits that may stand in for it (the head
    of the pull request it merged). ``verified``: the workflow succeeded on the first of them
    it ran on; ``failed``: it failed or was cancelled there; ``pending``: queued or running;
    ``unknown``: it never ran on any of them (or the branch could not be read). Other
    workflows (Pages, CodeQL, dependency graph) never stand in for CI.
    """
    for sha in commits:
        matching = [
            run for run in runs
            if run.get("workflowName") == workflow and run.get("headSha") == sha
            and run.get("event") in (None, "push", "pull_request", "workflow_dispatch", "schedule")
        ]
        if not matching:
            continue
        if any(run.get("status") != "completed" for run in matching):
            return "pending"
        return "verified" if all(run.get("conclusion") == "success" for run in matching) else "failed"
    return "unknown"


def fleet_drift(report: dict[str, Any]) -> list[str]:
    """Siblings that lag, lack or misstate lineage, cannot be read, have failing CI, or miss 'Related repos'."""
    drift = [
        f"{row['name']} ({row['status']})"
        for row in report.get("repos", [])
        if (row["relation"] == "derived" and row["status"] in ("update-available", "untracked", "unverified", "partial"))
        or row["status"] == "unavailable"
    ]
    drift += [
        f"{row['name']} (ci {row['ci']})"
        for row in report.get("repos", [])
        if row.get("ci") in ("failed", "unknown")
    ]
    drift += [
        f"{row['name']} (related-repos {row['related_repos']})"
        for row in report.get("repos", [])
        if row.get("related_repos") not in (None, "ok", "unknown")
    ]
    drift += [
        f"{row['name']} (security-gate failed)"
        for row in report.get("repos", [])
        if row.get("security_gate") == "failed"
    ]
    return drift


def _format_security_cell(row: dict[str, Any]) -> str:
    gate = row.get("security_gate") or "unknown"
    dep = row.get("dependabot_alerts")
    cql = row.get("codeql_alerts")
    sec = row.get("secret_alerts")
    pp = row.get("push_protection")
    alerts = []
    if isinstance(dep, int):
        alerts.append(f"D:{dep}")
    if isinstance(cql, int):
        alerts.append(f"C:{cql}")
    if isinstance(sec, int):
        alerts.append(f"S:{sec}")
    pp_label = "PP:on" if pp is True else ("PP:off" if pp is False else "")
    extras = ", ".join([x for x in (" ".join(alerts), pp_label) if x])
    return f"{gate} ({extras})" if extras else gate


def format_fleet_markdown(report: dict[str, Any]) -> str:
    latest = report.get("latest_boilerplate_version") or "unknown"
    lines = [
        f"Boilerplate latest release: `v{latest}`",
        "",
        "| Repository | Relation | App Release | Boilerplate | Status vs Latest | Last CI on default branch | Security Center | Open PRs | Protected | Pages | Related repos | Notes |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for row in report.get("repos", []):
        notes = []
        if row["boilerplate_version"] != "-" and not row["lineage_standard"]:
            notes.append("non-standard lineage block (`adopt` normalizes it)")
        if row["status"] == "untracked":
            notes.append("run `adopt`")
        if row["status"] == "unverified":
            notes.append("baseline unproven: run `verify --write`")
        if row["status"] == "partial":
            notes.append("merge files pending: finish `upgrade --apply`")
        if row["status"] == "unavailable":
            notes.append("repository or project-status.json could not be read")
        if row.get("ci") in ("failed", "unknown"):
            notes.append(f"CI ({row.get('ci_workflow', 'CI')}) {row['ci']} on the default branch head")
        if row.get("security_gate") == "failed":
            notes.append("Security Scan failed")
        related = row.get("related_repos") or "unknown"
        if related in ("missing", "stale"):
            notes.append("run `related --write`")
        bp = f"`v{row['boilerplate_version']}` (`{row['boilerplate_revision']}`)" if row["boilerplate_version"] != "-" else "`-`"
        lines.append(
            f"| [`{row['name']}`](https://github.com/{row['repo']}) | {row['relation']} | `{row['app_release']}` | {bp} | "
            f"**{row['status']}** | {row['last_ci']} | {_format_security_cell(row)} | {row['open_prs']} | "
            f"{'Yes' if row['main_protected'] else 'No'} | {'Yes' if row['pages'] else 'No'} | {related} | {'; '.join(notes) or '-'} |"
        )
    if report.get("unregistered"):
        lines += ["", "Unregistered repositories recording this boilerplate: " + ", ".join(f"`{r}`" for r in report["unregistered"])]
    return "\n".join(lines)


# --------------------------------------------------------------------------- CLI


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WebApp Boilerplate lineage, upgrades and sibling fleet")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--remote-url", default=None, help="Override the boilerplate Git URL (tests, mirrors)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ver = sub.add_parser("version", help="Compare the recorded boilerplate version with the latest release")
    p_ver.add_argument("--offline", action="store_true")
    p_ver.add_argument("--json", action="store_true")

    p_adopt = sub.add_parser("adopt", help="Record boilerplate lineage in an existing project")
    p_adopt.add_argument("--version", required=True)
    p_adopt.add_argument("--revision", default=None)

    p_verify = sub.add_parser("verify", help="Find the boilerplate commit whose managed files match this project")
    p_verify.add_argument("--revision", default=None, help="Check only this upstream commit")
    p_verify.add_argument("--write", action="store_true", help="Record the matching commit as the verified baseline")
    p_verify.add_argument("--json", action="store_true")

    p_up = sub.add_parser("upgrade", help="Inspect or apply boilerplate updates")
    mode = p_up.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Show CHANGELOG entries and upgrade notes")
    mode.add_argument("--plan", action="store_true", help="List changed files by manifest category")
    mode.add_argument("--apply", action="store_true", help="Merge managed (+ merge) files on a new branch")
    p_up.add_argument("--to", default=None, help="Target version (default: latest release)")
    p_up.add_argument("--branch", default=None)
    p_up.add_argument("--managed-only", action="store_true", help="Apply managed files only; merge files stay pending")
    p_up.add_argument("--from", dest="from_version", default=None,
                      help="Plan from this older release instead of the recorded one (recovery)")
    p_up.add_argument("--json", action="store_true")

    p_fleet = sub.add_parser("fleet", help="Status of every sibling in tools/siblings.json")
    p_fleet.add_argument("--json", action="store_true")
    p_fleet.add_argument("--markdown", action="store_true")
    p_fleet.add_argument("--discover", action="store_true", help="Also list unregistered repos that record this boilerplate")
    p_fleet.add_argument("--fail-on-drift", action="store_true", help="Exit 1 when a derived sibling lags or lacks lineage")

    p_reg = sub.add_parser("registry", help="Render README.md and PROJECTS.md from tools/siblings.json")
    p_reg_mode = p_reg.add_mutually_exclusive_group(required=True)
    p_reg_mode.add_argument("--check", action="store_true")
    p_reg_mode.add_argument("--write", action="store_true")

    p_rel = sub.add_parser("related", help="Render the 'Related repos' section of a sibling README from tools/siblings.json")
    p_rel.add_argument("--repo", required=True, help="Sibling as registered in tools/siblings.json (OWNER/NAME)")
    p_rel.add_argument("--dir", type=Path, required=True, help="Local checkout of that sibling")
    p_rel_mode = p_rel.add_mutually_exclusive_group(required=True)
    p_rel_mode.add_argument("--check", action="store_true")
    p_rel_mode.add_argument("--write", action="store_true")

    p_sec = sub.add_parser("security-sync", help="Enable Dependabot alerts, automated fixes, secret scanning, push protection & CodeQL")
    sec_tgt = p_sec.add_mutually_exclusive_group(required=True)
    sec_tgt.add_argument("--repo", help="GitHub OWNER/NAME repository")
    sec_tgt.add_argument("--all-fleet", action="store_true", help="Apply to boilerplate and every sibling in tools/siblings.json")

    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "version":
            info = get_version_info(root, offline=args.offline, remote_url=args.remote_url)
            if args.json:
                _print_json(info)
            else:
                current = f"v{info['current_version']}" if info["current_version"] else "none recorded"
                latest = f"v{info['latest_version']}" if info["latest_version"] else "unknown"
                print(f"{info['project_name']}: boilerplate {current}, latest {latest} -> {info['status']}")
                if info["hint"]:
                    print(f"hint: {info['hint']}")
            return 0
        if args.command == "adopt":
            _print_json(adopt_boilerplate(root, args.version, revision=args.revision, remote_url=args.remote_url))
            return 0
        if args.command == "verify":
            result = verify_baseline(root, revision=args.revision, write=args.write, remote_url=args.remote_url)
            if args.json:
                _print_json(result)
            elif result["matched_revision"]:
                note = " and recorded as verified" if result["written"] else " (add --write to record it)"
                print(f"Managed files match boilerplate commit {result['matched_revision'][:12]}{note}.")
                if result["missing_locally"]:
                    print(f"Deleted in this project (ignored): {', '.join(result['missing_locally'])}")
            else:
                closest = result["closest"] or {}
                print(
                    f"No boilerplate commit after v{result['version']} matches the managed files "
                    f"({result['candidates_checked']} checked). Closest: {str(closest.get('revision', '-'))[:12]} with "
                    f"{len(closest.get('differing', []))} differing file(s): {', '.join(closest.get('differing', [])[:10])}",
                    file=sys.stderr,
                )
                print("Record the baseline yourself with `adopt --version X.Y.Z --revision <sha>` once you know it.", file=sys.stderr)
                return 1
            return 0
        if args.command == "upgrade":
            if args.check:
                result = upgrade_check(root, to_version=args.to, remote_url=args.remote_url, from_version=args.from_version)
                if args.json:
                    _print_json(result)
                else:
                    print(f"Boilerplate v{result['from_version']} -> v{result['to_version']}")
                    if result.get("hint"):
                        print(f"hint: {result['hint']}")
                    for entry in result["entries"]:
                        print(f"\n## v{entry['version']} ({entry['date']})")
                        print(entry["upgrade_notes"] or "(no upgrade notes)")
                return 0
            if args.plan:
                plan = upgrade_plan(root, to_version=args.to, remote_url=args.remote_url, from_version=args.from_version)
                plan.pop("manifest", None)
                if args.json:
                    _print_json(plan)
                else:
                    print(f"Boilerplate v{plan['from_version']} -> v{plan['to_version']} ({plan['from_ref'][:12]}..{plan['to_ref']})")
                    for category, items in plan["changes"].items():
                        label = category + (" (skipped)" if category in ("project_owned", "unclassified") else "")
                        print(f"\n{label}: {len(items)}")
                        for item in items:
                            print(f"  {item['status']}  {item['local_path']}")
                return 0
            result = upgrade_apply(
                root, to_version=args.to, branch=args.branch, remote_url=args.remote_url,
                managed_only=args.managed_only, from_version=args.from_version,
            )
            result.pop("changelog_entries", None)
            _print_json(result)
            if result["conflict"]:
                print("\nResolve the conflict markers, then record the new lineage with "
                      f"`python tools/boilerplate_upgrade.py adopt --version {result['to_version']}`.", file=sys.stderr)
                return 1
            if result["pending_merge"]:
                print(f"\n{len(result['pending_merge'])} merge file(s) are pending; the recorded version stays until "
                      "`upgrade --apply` (without --managed-only) brings them in.", file=sys.stderr)
            print("\nNext: review `git diff`, run pytest + security_audit.py, commit and open a PR.", file=sys.stderr)
            return 0
        if args.command == "fleet":
            report = collect_fleet_status(root, discover=args.discover)
            print(format_fleet_markdown(report) if args.markdown or not args.json else json.dumps(report, indent=2))
            drift = fleet_drift(report)
            if drift and args.fail_on_drift:
                print("Fleet drift: " + ", ".join(drift), file=sys.stderr)
                return 1
            return 0
        if args.command == "registry":
            targets = registry_targets(root)
            stale = [p for p, text in targets.items() if p.read_text(encoding="utf-8") != text]
            if args.write:
                for path in stale:
                    path.write_text(targets[path], encoding="utf-8", newline="\n")
                print(f"Registry rendered into {len(stale)} file(s).")
                return 0
            if stale:
                names = ", ".join(p.relative_to(root).as_posix() for p in stale)
                print(f"Out of date with {SIBLINGS_PATH}: {names}. Run `registry --write`.", file=sys.stderr)
                return 1
            print("Registry in sync.")
            return 0
        if args.command == "related":
            readme, expected, newline = related_target(root, args.repo, args.dir)
            current = readme.read_bytes().decode("utf-8").replace("\r\n", "\n")
            if args.write:
                if current != expected:
                    readme.write_bytes(expected.replace("\n", newline).encode("utf-8"))
                    print(f"Related repos rendered into {readme}.")
                else:
                    print(f"{readme} is already up to date.")
                return 0
            if current != expected:
                print(f"{readme} is out of date with {SIBLINGS_PATH}. "
                      f"Run `related --repo {args.repo} --dir {args.dir} --write`.", file=sys.stderr)
                return 1
            print(f"{readme} is up to date.")
            return 0
        if args.command == "security-sync":
            targets = [args.repo] if args.repo else [DEFAULT_REPO, *(s["repo"] for s in load_siblings(root)["siblings"])]
            _print_json([enable_repo_security(repo) for repo in targets])
            return 0
    except (ValueError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", None)
        print(f"ERROR: {exc}" + (f"\n{detail}" if detail else ""), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
