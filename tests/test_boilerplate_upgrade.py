"""Tests for tools/boilerplate_upgrade.py: lineage, registry, manifest coverage and upgrades.

The upgrade tests build a throwaway upstream boilerplate and a derived project (renamed
package, own release tags) as local Git repositories, so no network access is needed.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import boilerplate_upgrade as bu  # noqa: E402

UPSTREAM = bu.DEFAULT_REPO
STATE = bu._read_status(REPO_ROOT)
IS_TEMPLATE = STATE.get("kind") == "template"


# --------------------------------------------------------------------------- lineage


def test_read_lineage_accepts_standard_list_and_portuguese_shapes():
    standard = {"boilerplate": {"repo": UPSTREAM, "version": "v1.0.1", "revision": "a" * 40, "synced_at": "2026-12-12"}}
    assert bu.read_lineage(standard) == {"repo": UPSTREAM, "version": "1.0.1", "revision": "a" * 40, "synced_at": "2026-12-12"}

    portuguese_list = {
        "boilerplate": [
            {"repositorio": UPSTREAM, "versao": "v1.0.1", "revisao": "b" * 40},
            {"repositorio": "LegendaryLionMan/legendarylionman-m5stack-stopwatch-boilerplate", "versao": "v1.7.0"},
        ]
    }
    lineage = bu.read_lineage(portuguese_list)
    assert lineage["version"] == "1.0.1" and lineage["revision"] == "b" * 40

    assert bu.read_lineage({"stage": "05. Go-Live"}) is None
    assert bu.read_lineage({"boilerplate": {"repo": "Other/boilerplate", "version": "2.0.0"}}) is None


def test_write_lineage_keeps_other_boilerplates_of_a_list():
    state = {
        "boilerplate": [
            {"repositorio": UPSTREAM, "versao": "v1.0.1"},
            {"repositorio": "LegendaryLionMan/legendarylionman-m5stack-stopwatch-boilerplate", "versao": "v1.7.0"},
        ]
    }
    bu.write_lineage(state, {"version": "1.1.0", "revision": "c" * 40})
    assert state["boilerplate"][0]["repo"] == UPSTREAM and state["boilerplate"][0]["version"] == "1.1.0"
    assert state["boilerplate"][1]["versao"] == "v1.7.0"
    assert state["template_revision"] == "c" * 40


def test_identity_renames_match_bootstrap():
    identity = {"name": "Aura Studio", "slug": "aura-studio", "package": "aura_studio", "repo": "TestOrg/aura-studio"}
    pairs = bu.identity_replacements(identity)
    text = "from webapp_starter import x  # WEBAPP_STARTER_ROOT webapp-starter WebApp Starter " + UPSTREAM
    assert bu.rename_text(text, pairs) == "from aura_studio import x  # AURA_STUDIO_ROOT aura-studio Aura Studio TestOrg/aura-studio"
    assert bu.map_path("src/webapp_starter/mmx.py", identity) == "src/aura_studio/mmx.py"
    assert bu.map_path("tools/qa_capture.py", identity) == "tools/qa_capture.py"
    assert bu.canonical_path("src/aura_studio/mmx.py", identity) == "src/webapp_starter/mmx.py"
    assert bu.canonical_path("src/aura_studio_extra/x.py", identity) == "src/aura_studio_extra/x.py"
    assert bu.canonical_path("tools/qa_capture.py", None) == "tools/qa_capture.py"


# --------------------------------------------------------------------------- repository contract


def test_every_tracked_file_is_classified_by_the_manifest():
    manifest = bu.load_manifest(REPO_ROOT)
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    ).stdout.splitlines()
    if not tracked:
        pytest.skip("not a git checkout")
    # A derived project's renamed package is classified under the boilerplate's name.
    identity = None if IS_TEMPLATE else bu.project_identity(REPO_ROOT, STATE)
    unclassified = [
        path for path in tracked if bu.classify_path(bu.canonical_path(path, identity), manifest) == "unclassified"
    ]
    assert unclassified == [], f"Add these paths to tools/boilerplate-manifest.json: {unclassified}"


def test_registry_sections_match_siblings_json():
    data = bu.load_siblings(REPO_ROOT)
    for path, expected in bu.registry_targets(REPO_ROOT).items():
        assert path.read_text(encoding="utf-8") == expected, (
            f"{path.name} is out of date; run `python tools/boilerplate_upgrade.py registry --write`"
        )
    if not IS_TEMPLATE:
        # A derived project starts with an empty registry and no showcase of its own.
        assert data["siblings"] == []
        assert bu.README_MARKERS[0] not in (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        return
    assert {entry["repo"] for entry in data["siblings"]} >= {
        "LegendaryLionMan/pocket-fables",
        "LegendaryLionMan/ia-leiloes",
        "LegendaryLionMan/grundkenntnistest-zurich",
        "LegendaryLionMan/sonic-sounds",
    }


def test_checkout_reports_its_version_offline():
    info = bu.get_version_info(REPO_ROOT, offline=True)
    assert info["status"] == "offline"
    if IS_TEMPLATE:
        assert info["kind"] == "template"
        assert info["current_version"] == json.loads((REPO_ROOT / "tools" / "branding.json").read_text(encoding="utf-8"))["version"]
    else:
        # A derived project reports the boilerplate version it records, not its own.
        lineage = bu.read_lineage(STATE)
        assert info["kind"] == "project"
        assert lineage is not None, "project-status.json has no boilerplate lineage; run `boilerplate_upgrade.py adopt`"
        assert info["current_version"] == lineage["version"]


def test_fleet_drift_ignores_adopted_and_up_to_date_siblings():
    report = {
        "latest_boilerplate_version": "1.1.0",
        "repos": [
            {"name": "a", "repo": "o/a", "relation": "derived", "status": "update-available"},
            {"name": "b", "repo": "o/b", "relation": "derived", "status": "up-to-date"},
            {"name": "c", "repo": "o/c", "relation": "adopted", "status": "adopted"},
            {"name": "d", "repo": "o/d", "relation": "derived", "status": "untracked"},
        ],
    }
    assert bu.fleet_drift(report) == ["a (update-available)", "d (untracked)"]


# --------------------------------------------------------------------------- related repos


def _registry() -> dict:
    return {
        "schema_version": 1,
        "boilerplate_repo": UPSTREAM,
        "siblings": [
            {"repo": "LegendaryLionMan/pocket-fables", "title": "Pocket Fables", "relation": "derived",
             "created_from": "1.0.1", "branch": "main", "summary": "Storybooks."},
            {"repo": "LegendaryLionMan/grundkenntnistest-zurich", "title": "Grundkenntnistest Zürich",
             "relation": "adopted", "branch": "main", "summary": "Card game."},
        ],
    }


def test_related_section_names_the_boilerplate_and_the_other_siblings():
    data = _registry()
    body = bu.render_related_section(data, "LegendaryLionMan/grundkenntnistest-zurich")
    assert "adopted into the boilerplate family" in body
    assert f"| [**WebApp Boilerplate**](https://github.com/{UPSTREAM}) |" in body
    assert "| [Pocket Fables](https://github.com/LegendaryLionMan/pocket-fables) | Storybooks. |" in body
    assert "grundkenntnistest-zurich" not in body
    assert "created from boilerplate `v1.0.1`" in bu.render_related_section(data, "LegendaryLionMan/pocket-fables")
    with pytest.raises(ValueError, match="not a registered sibling"):
        bu.render_related_section(data, "LegendaryLionMan/unknown")


def test_related_section_is_appended_once_then_updated_in_place():
    data = _registry()
    body = bu.render_related_section(data, "LegendaryLionMan/pocket-fables")
    once = bu.apply_related_section("# App\n\nText.\n", body)
    assert once.startswith("# App\n\nText.\n\n---\n\n" + bu.RELATED_HEADING + "\n\n" + bu.RELATED_MARKERS[0])
    assert once.endswith(f"{bu.RELATED_MARKERS[0]}\n{body}\n{bu.RELATED_MARKERS[1]}\n")
    assert bu.apply_related_section(once, body) == once
    updated = bu.apply_related_section(once, body + "\n| X | Y |")
    assert updated.count(bu.RELATED_MARKERS[0]) == 1 and "| X | Y |" in updated
    assert bu.related_status(data, "LegendaryLionMan/pocket-fables", once) == "ok"
    assert bu.related_status(data, "LegendaryLionMan/pocket-fables", updated) == "stale"
    assert bu.related_status(data, "LegendaryLionMan/pocket-fables", "# App\n") == "missing"
    assert bu.related_status(data, "LegendaryLionMan/pocket-fables", None) == "unknown"


def test_related_cli_writes_and_checks_a_crlf_sibling_checkout(tmp_path):
    root = tmp_path / "boilerplate"
    (root / "tools").mkdir(parents=True)
    (root / "tools" / "siblings.json").write_text(json.dumps(_registry()), encoding="utf-8")
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    (sibling / "README.md").write_bytes(b"# App\r\n\r\nText.\r\n")

    args = ["--root", str(root), "related", "--repo", "LegendaryLionMan/pocket-fables", "--dir", str(sibling)]
    assert bu.main([*args, "--check"]) == 1
    assert bu.main([*args, "--write"]) == 0
    assert bu.main([*args, "--check"]) == 0
    raw = (sibling / "README.md").read_bytes()
    assert b"\r\n" in raw and raw.count(b"\r\n") == raw.count(b"\n")
    assert b"<!-- related-repos:start -->" in raw

    # The boilerplate README shows the sibling showcase instead of a self-referencing block.
    assert bu.main(["--root", str(root), "related", "--repo", "LegendaryLionMan/pocket-fables", "--dir", str(root), "--write"]) == 1
    assert bu.main(["--root", str(root), "related", "--repo", "LegendaryLionMan/pocket-fables", "--dir", str(tmp_path / "nowhere"), "--check"]) == 1


def test_fleet_drift_flags_missing_or_stale_related_repos():
    report = {"repos": [
        {"name": "a", "repo": "o/a", "relation": "derived", "status": "up-to-date", "related_repos": "missing"},
        {"name": "b", "repo": "o/b", "relation": "adopted", "status": "adopted", "related_repos": "ok"},
        {"name": "c", "repo": "o/c", "relation": "adopted", "status": "adopted", "related_repos": "stale"},
        {"name": "d", "repo": "o/d", "relation": "adopted", "status": "adopted", "related_repos": "unknown"},
    ]}
    assert bu.fleet_drift(report) == ["a (related-repos missing)", "c (related-repos stale)"]


# --------------------------------------------------------------------------- upgrade end to end

_GIT = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "init.defaultBranch=main"]

MANIFEST = {
    "schema_version": 1,
    "boilerplate_repo": UPSTREAM,
    "managed": ["tools/**", "src/webapp_starter/mmx.py"],
    "merge": [],
    "project_owned": ["README.md", "CHANGELOG.md", "project-status.json"],
    "upstream_reference": ["tools/boilerplate-manifest.json"],
}

MMX_V1 = '''"""webapp_starter mmx client."""
MODEL = "MiniMax-M4"


def parse(line):
    return line.split(":", 1)[1]


def env_name():
    return "WEBAPP_STARTER_MMX_CMD"
'''


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run([*_GIT, *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def _commit(root: Path, message: str, tag: str | None = None) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)
    if tag:
        _git(root, "tag", "-a", tag, "-m", tag)
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture()
def repos(tmp_path: Path) -> dict[str, object]:
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    _git(upstream, "init", "-q")
    _write(upstream, {
        "project-status.json": json.dumps({"name": "WebApp Starter", "kind": "template", "stage": "04", "focus": "x"}),
        "tools/boilerplate-manifest.json": json.dumps(MANIFEST, indent=2),
        "src/webapp_starter/mmx.py": MMX_V1,
        "README.md": "# WebApp Starter\n",
        "CHANGELOG.md": "# Changelog\n\n## [v1.0.0] - 2026-12-01\n\n### Added\n- First.\n",
    })
    v1 = _commit(upstream, "v1.0.0", tag="v1.0.0")

    # A derived project as tools/bootstrap.py leaves it, with its own release tag v1.0.0.
    derived = tmp_path / "derived"
    derived.mkdir()
    _git(derived, "init", "-q")
    pairs = bu.identity_replacements({"name": "Aura Studio", "slug": "aura-studio", "package": "aura_studio", "repo": "TestOrg/aura-studio"})
    _write(derived, {
        "project-status.json": json.dumps({
            "name": "Aura Studio", "slug": "aura-studio", "kind": "project", "stage": "02", "focus": "x",
            "github": {"repository": "TestOrg/aura-studio"},
            "boilerplate": {"repo": UPSTREAM, "version": "1.0.0", "revision": v1, "synced_at": "2026-12-01"},
        }, indent=2),
        "tools/boilerplate-manifest.json": json.dumps(MANIFEST, indent=2),
        "src/aura_studio/mmx.py": bu.rename_text(MMX_V1, pairs).replace('MODEL = "MiniMax-M4"', 'MODEL = "MiniMax-M4"  # app tweak'),
        "README.md": "# Aura Studio\n\nOur own README.\n",
        "CHANGELOG.md": "# Changelog\n\n## [v1.0.0] - 2026-12-05\n- App release.\n",
    })
    own_v1 = _commit(derived, "app v1.0.0", tag="v1.0.0")

    # Upstream v1.1.0: a bug fix in mmx.py, a new tool and README/CHANGELOG changes.
    _write(upstream, {
        "src/webapp_starter/mmx.py": MMX_V1.replace(
            'return line.split(":", 1)[1]', 'return line if line[1:2] == ":" else line.split(":", 1)[1]'
        ),
        "tools/new_tool.py": "from webapp_starter import mmx\nPREFIX = 'WEBAPP_STARTER'\n",
        "README.md": "# WebApp Starter\n\nNew upstream README text.\n",
        "CHANGELOG.md": (
            "# Changelog\n\n## [v1.1.0] - 2026-12-12\n\n### Fixed\n- Drive letters.\n\n"
            "### Upgrade notes for derived projects\n- Run pytest.\n\n"
            "## [v1.0.0] - 2026-12-01\n\n### Added\n- First.\n"
        ),
    })
    v2 = _commit(upstream, "v1.1.0", tag="v1.1.0")
    return {"upstream": upstream, "derived": derived, "v1": v1, "v2": v2, "own_v1": own_v1, "url": upstream.as_posix()}


def test_upgrade_check_and_plan_map_the_renamed_package(repos):
    derived, url = repos["derived"], repos["url"]
    check = bu.upgrade_check(derived, remote_url=url)
    assert check["from_version"] == "1.0.0" and check["to_version"] == "1.1.0"
    assert [e["version"] for e in check["entries"]] == ["1.1.0"]
    assert check["entries"][0]["upgrade_notes"] == "- Run pytest."

    plan = bu.upgrade_plan(derived, remote_url=url)
    managed = {item["local_path"] for item in plan["changes"]["managed"]}
    assert managed == {"src/aura_studio/mmx.py", "tools/new_tool.py"}
    assert {item["path"] for item in plan["changes"]["project_owned"]} == {"README.md", "CHANGELOG.md"}

    # Upstream tags live in their own namespace: the project's v1.0.0 is untouched.
    assert _git(derived, "rev-parse", "v1.0.0^{commit}") == repos["own_v1"]
    assert _git(derived, "rev-parse", f"{bu.TAG_NAMESPACE}/v1.0.0^{{commit}}") == repos["v1"]


def test_upgrade_apply_merges_fixes_into_the_renamed_project(repos):
    derived, url = repos["derived"], repos["url"]
    result = bu.upgrade_apply(derived, remote_url=url)

    assert result["branch"] == "chore/boilerplate-upgrade-v1.1.0"
    assert _git(derived, "branch", "--show-current") == "chore/boilerplate-upgrade-v1.1.0"
    assert sorted(result["applied"]) == ["src/aura_studio/mmx.py", "tools/new_tool.py"]
    assert result["conflict"] == []

    mmx_text = (derived / "src" / "aura_studio" / "mmx.py").read_text(encoding="utf-8")
    assert 'MODEL = "MiniMax-M4"  # app tweak' in mmx_text  # project edit kept
    assert 'line[1:2] == ":"' in mmx_text  # upstream fix merged
    assert '"AURA_STUDIO_MMX_CMD"' in mmx_text and "webapp_starter" not in mmx_text

    assert (derived / "tools" / "new_tool.py").read_text(encoding="utf-8") == "from aura_studio import mmx\nPREFIX = 'AURA_STUDIO'\n"
    assert (derived / "README.md").read_text(encoding="utf-8") == "# Aura Studio\n\nOur own README.\n"

    status = json.loads((derived / "project-status.json").read_text(encoding="utf-8"))
    assert status["boilerplate"]["version"] == "1.1.0"
    assert status["boilerplate"]["revision"] == repos["v2"]


def test_upgrade_apply_reports_conflicts_and_keeps_the_old_lineage(repos):
    derived, url = repos["derived"], repos["url"]
    mmx_path = derived / "src" / "aura_studio" / "mmx.py"
    mmx_path.write_text(
        mmx_path.read_text(encoding="utf-8").replace('return line.split(":", 1)[1]', 'return line.rsplit(":", 1)[-1]'),
        encoding="utf-8", newline="\n",
    )
    _commit(derived, "local change on the same line")

    result = bu.upgrade_apply(derived, remote_url=url)
    assert result["conflict"] == ["src/aura_studio/mmx.py"]
    assert "<<<<<<< project" in mmx_path.read_text(encoding="utf-8")
    status = json.loads((derived / "project-status.json").read_text(encoding="utf-8"))
    assert status["boilerplate"]["version"] == "1.0.0"


def test_upgrade_apply_requires_a_clean_tree(repos):
    derived = repos["derived"]
    (derived / "scratch.txt").write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="Commit or stash"):
        bu.upgrade_apply(derived, remote_url=repos["url"])


def test_adopt_records_a_baseline_from_the_upstream_tag(repos):
    derived = repos["derived"]
    state = json.loads((derived / "project-status.json").read_text(encoding="utf-8"))
    state["boilerplate"] = [{"repositorio": UPSTREAM, "versao": "v1.0.0"}]
    (derived / "project-status.json").write_text(json.dumps(state), encoding="utf-8")

    lineage = bu.adopt_boilerplate(derived, "v1.1.0", remote_url=repos["url"])
    assert lineage["version"] == "1.1.0" and lineage["revision"] == repos["v2"]
    stored = json.loads((derived / "project-status.json").read_text(encoding="utf-8"))
    assert stored["boilerplate"][0] == {"repo": UPSTREAM, "version": "1.1.0", "revision": repos["v2"], "synced_at": lineage["synced_at"]}


def test_upgrade_apply_keeps_crlf_working_copies_conflict_free(repos):
    derived, url = repos["derived"], repos["url"]
    mmx_path = derived / "src" / "aura_studio" / "mmx.py"
    # A Windows checkout with core.autocrlf=true: CRLF on disk, LF in Git, clean status.
    _git(derived, "config", "core.autocrlf", "true")
    mmx_path.unlink()
    _git(derived, "checkout", "--", "src/aura_studio/mmx.py")
    assert b"\r\n" in mmx_path.read_bytes()
    assert _git(derived, "status", "--porcelain") == ""

    result = bu.upgrade_apply(derived, remote_url=url)
    assert result["conflict"] == []
    merged = mmx_path.read_bytes()
    assert b'line[1:2] == ":"' in merged and b"# app tweak" in merged
    assert merged.count(b"\r\n") == merged.count(b"\n")

