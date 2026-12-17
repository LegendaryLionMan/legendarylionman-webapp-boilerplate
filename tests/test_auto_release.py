"""Release on merge (managed by the WebApp Boilerplate; identical in every repository).

1–4 merged PRs -> patch, 5+ -> minor, major only by the owner; plus a check of this
repository's own ``tools/release.json`` so a renamed version field is caught in CI.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import shutil
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("auto_release", REPO_ROOT / "tools" / "auto_release.py")
ar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ar)

DAY = dt.date(2026, 12, 13)


@pytest.mark.parametrize(
    ("count", "requested", "expected"),
    [(0, "auto", None), (1, "auto", "patch"), (4, "auto", "patch"), (5, "auto", "minor"), (9, "auto", "minor"),
     (1, "major", "major"), (0, "patch", "patch")],
)
def test_decide_bump(count, requested, expected):
    assert ar.decide_bump(count, requested) == expected


def test_auto_never_picks_major():
    assert all(ar.decide_bump(n) != "major" for n in range(50))


@pytest.mark.parametrize(
    ("current", "part", "expected"),
    [("1.1.1", "patch", "1.1.2"), ("1.1.9", "patch", "1.1.10"), ("1.1.4", "minor", "1.2.0"), ("1.2.3", "major", "2.0.0")],
)
def test_next_version(current, part, expected):
    assert ar.next_version(current, part) == expected


def test_release_prs_end_the_range_and_never_count():
    commits = [
        [{"number": 7, "title": "fix: later"}],
        [{"number": 6, "title": "release: v1.1.2"}],
        [{"number": 3, "title": "docs: earlier"}],
    ]
    assert ar.prs_until_release(commits) == [{"number": 7, "title": "fix: later"}]
    assert ar.release_version_of([{"number": 6, "title": "release: v1.1.2"}]) == "1.1.2"
    assert not ar.is_release_pr({"title": "release notes for v2"})


CL_BRACKETS = {"unreleased": "## [Unreleased]", "heading": "## [v{version}] - {date}",
               "changes_heading": "### Changed", "pr_heading": "### Pull requests"}


def test_roll_changelog_moves_unreleased_and_lists_prs():
    text = "# Changelog\n\n## [Unreleased]\n\n### Fixed\n- A bug.\n\n## [v1.1.1] - 2026-12-12\n\n### Added\n- Old.\n"
    out = ar.roll_changelog(text, CL_BRACKETS, "1.1.2", DAY, [{"number": 3, "title": "fix: a bug"}])
    assert ("## [Unreleased]\n\n## [v1.1.2] - 2026-12-13\n\n### Fixed\n- A bug.\n\n### Pull requests\n"
            "- fix: a bug (#3)\n\n## [v1.1.1] - 2026-12-12") in out
    assert out.count("- Old.") == 1


def test_roll_changelog_without_unreleased_section_and_other_formats():
    cl = {**CL_BRACKETS, "unreleased": "", "heading": "## [{version}] — {date}"}
    text = "# Changelog\n\nIntro.\n\n## [0.4.0] — 2026-12-08\n\n- Old.\n"
    out = ar.roll_changelog(text, cl, "0.4.1", DAY, [{"number": 2, "title": "docs: x"}])
    assert "Intro.\n\n## [0.4.1] — 2026-12-13\n\n### Changed\n- docs: x (#2)\n\n## [0.4.0] — 2026-12-08" in out

    pt = {**CL_BRACKETS, "unreleased": "", "heading": "## {version} · {date_pt}"}
    text = "# Histórico\n\n## 0.1.0 · 12 de dezembro de 2026\n\n## Atlas interativo\n- Old.\n"
    out = ar.roll_changelog(text, pt, "0.1.1", DAY, [{"number": 4, "title": "fix: y"}])
    assert out.startswith("# Histórico\n\n## 0.1.1 · 13 de dezembro de 2026\n\n### Changed\n- fix: y (#4)\n\n## 0.1.0 ·")
    assert ar.changelog_section(out, pt, "0.1.1").strip() == "### Changed\n- fix: y (#4)"


def test_date_fields():
    assert ar.date_fields(DAY) == {"date": "2026-12-13", "date_de": "13.12.2026", "date_pt": "13 de dezembro de 2026"}


def test_pattern_does_not_touch_longer_versions(tmp_path: Path):
    (tmp_path / "v.txt").write_text('__version__ = "1.1.1"\nsee v1.1.10\n', encoding="utf-8")
    cfg = {"version_file": {"path": "v.txt", "pattern": '__version__ = "{version}"'},
           "files": [{"path": "v.txt", "pattern": "see v{version}"}]}
    with pytest.raises(SystemExit):  # "see v1.1.1" must not match "see v1.1.10"
        ar.apply_version(cfg, tmp_path, "1.1.1", "1.1.2", DAY)


# ---------------------------------------------------------------- this repository's config
def test_this_repository_config_bumps_every_field(tmp_path: Path):
    cfg = ar.load_config(REPO_ROOT)
    paths = {cfg["version_file"]["path"], *(f["path"] for f in cfg["files"]), cfg["changelog"]["path"]}
    for rel in paths:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, tmp_path / rel)
    old = ar.read_version(cfg, REPO_ROOT)
    new = ar.next_version(old, "patch")
    ar.apply_version(cfg, tmp_path, old, new, DAY)  # raises if any configured pattern is missing
    assert ar.read_version(cfg, tmp_path) == new
    cl = cfg["changelog"]
    text = (tmp_path / cl["path"]).read_text(encoding="utf-8")
    rolled = ar.roll_changelog(text, cl, new, DAY, [{"number": 1, "title": "x"}])
    assert ar.changelog_section(rolled, cl, new)


def test_this_repository_workflows_support_the_release():
    cfg = ar.load_config(REPO_ROOT)
    workflows = REPO_ROOT / ".github" / "workflows"
    assert (workflows / "auto-release.yml").is_file()
    names = [p["workflow"] for p in cfg["publish"]]
    assert cfg["check_workflows"], "check_workflows must list the workflows that report the required checks"
    for name in names:
        assert "workflow_dispatch:" in (workflows / name).read_text(encoding="utf-8"), f"{name} needs workflow_dispatch"
    guarded = [p.name for p in workflows.glob("*.yml") if "auto_release.py guard" in p.read_text(encoding="utf-8")]
    assert guarded, "a required CI job must run `python tools/auto_release.py guard`"
    assert set(guarded) <= set(cfg["check_workflows"]), "the guard must run in a required check workflow"


def test_release_workflow_opens_with_release_token_and_merges_with_github_token():
    text = (REPO_ROOT / ".github" / "workflows" / "auto-release.yml").read_text(encoding="utf-8")
    # Opened with the owner's token so GitHub runs the release pull request's checks.
    assert text.count("GH_TOKEN: ${{ secrets.RELEASE_TOKEN || github.token }}") == 2
    # Merged with GITHUB_TOKEN so the merge starts no second release run; Publish starts the rest.
    assert 'GH_TOKEN="$MERGE_TOKEN" gh pr merge' in text and "MERGE_TOKEN: ${{ github.token }}" in text
    assert "gh workflow run \"$wf\" --ref \"$TAG\"" in text
    assert "--force-with-lease=" in text and "git push --force origin" not in text
    assert "isCrossRepository == false" in text
    assert "pending_commit" in text


def test_pending_release_info_scans_past_subsequent_merges(monkeypatch):
    monkeypatch.setattr(ar, "read_version", lambda _cfg: "1.2.0")
    monkeypatch.setattr(
        ar,
        "_run",
        lambda *cmd: "v1.1.0\n" if cmd[:2] == ("git", "tag") else "sha_later\nsha_rel\nsha_feat\n",
    )
    pulls = {
        "sha_later": [{"number": 12, "title": "fix: post-release merge"}],
        "sha_rel": [{"number": 11, "title": "release: v1.2.0"}],
        "sha_feat": [{"number": 10, "title": "feat: feature"}],
    }
    monkeypatch.setattr(ar, "_pulls_of", lambda _repo, sha, _branch: pulls[sha])
    monkeypatch.setattr(
        ar.subprocess,
        "run",
        lambda *a, **kw: type("P", (), {"returncode": 1})(),
    )
    cfg = {**ar.DEFAULTS, "branch": "main", "tag_prefix": "v"}
    assert ar.pending_release_info("o/r", cfg) == ("1.2.0", "sha_rel")
    assert ar.pending_release("o/r", cfg) == "1.2.0"


def _event(ref="release/v1.2.4", title="release: v1.2.4", fork=False):
    repo = {"full_name": "owner/repo"}
    head_repo = {"full_name": "someone/repo"} if fork else repo
    return {"pull_request": {"title": title, "head": {"ref": ref, "repo": head_repo}, "base": {"repo": repo}}}


@pytest.mark.parametrize(
    ("event", "base", "head", "allowed"),
    [
        (_event(), "1.2.3", "1.2.4", True),
        (_event(ref="release/v1.3.0", title="release: v1.3.0"), "1.2.9", "1.3.0", True),
        (_event(ref="feature/x"), "1.2.3", "1.2.4", False),
        (_event(title="feat: bump"), "1.2.3", "1.2.4", False),
        (_event(ref="release/v1.2.5", title="release: v1.2.5"), "1.2.3", "1.2.4", False),
        (_event(ref="release/v1.2.2", title="release: v1.2.2"), "1.2.3", "1.2.2", False),
        (_event(fork=True), "1.2.3", "1.2.4", False),
        ({}, "1.2.3", "1.2.4", False),
    ],
)
def test_guard_lets_only_the_release_pull_request_through(event, base, head, allowed):
    assert ar.release_pr_of(event, {"tag_prefix": "v"}, base, head) is allowed


def test_first_release_scans_a_configurable_number_of_commits(monkeypatch, capsys):
    shas = [f"c{i}" for i in range(12)]
    calls: list[tuple[str, ...]] = []

    def fake_run(*cmd: str) -> str:
        calls.append(cmd)
        if cmd[:2] == ("git", "tag"):
            return "v1.0.0\nv1.1.0\n"  # inherited from the boilerplate: newer than the project
        count = int(next(a for a in cmd if a.startswith("--max-count=")).split("=")[1])
        return "\n".join(shas[:count])

    seen: list[str] = []
    monkeypatch.setattr(ar, "_run", fake_run)
    monkeypatch.setattr(ar, "_pulls_of", lambda repo, sha, branch: seen.append(sha) or [{"number": len(seen), "title": "x"}])
    cfg = {**ar.DEFAULTS, "first_release_scan": 10}
    tag, _ = ar.merged_prs_since_last_tag("o/r", cfg, current="0.1.0")
    assert tag is None and seen == shas[:10]
    assert "first_release_scan" in capsys.readouterr().err

    seen.clear()
    cfg["first_release_scan"] = 50  # history shorter than the limit: everything, no note
    ar.merged_prs_since_last_tag("o/r", cfg, current="0.1.0")
    assert seen == shas and capsys.readouterr().err == ""


def test_last_release_tag_ignores_inherited_boilerplate_tags():
    tags = ["v1.0.0", "v1.0.1", "v1.1.0", "v0.1.0", "v0.1.1", "not-a-version", "v0.2.0-rc1"]
    # A project at 0.1.1 that was cloned from the boilerplate (with its v1.x tags).
    assert ar.last_release_tag(tags, "0.1.1") == "v0.1.1"
    assert ar.last_release_tag(tags, "0.1.0") == "v0.1.0"
    assert ar.last_release_tag(["v1.0.0", "v1.1.0"], "0.1.0") is None  # first release of the project
    assert ar.last_release_tag([], "1.0.0") is None
    assert ar.last_release_tag(["rel-2.0.0", "rel-1.0.0"], "2.0.0", prefix="rel-") == "rel-2.0.0"


def test_check_tag_accepts_only_the_released_version(tmp_path: Path):
    cfg = ar.load_config(REPO_ROOT)
    paths = {cfg["version_file"]["path"], *(f["path"] for f in cfg["files"]), cfg["changelog"]["path"]}
    for rel in paths:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, tmp_path / rel)
    old = ar.read_version(cfg, tmp_path)
    new = ar.next_version(old, "patch")
    prefix = cfg["tag_prefix"]

    assert ar.tag_mismatches(cfg, tmp_path, "main") == [f"'main' is not a release tag ({prefix}MAJOR.MINOR.PATCH)"]
    assert ar.tag_mismatches(cfg, tmp_path, f"{prefix}{new}-rc1")
    stale = ar.tag_mismatches(cfg, tmp_path, f"{prefix}{new}")  # the tag is ahead of the files
    assert stale and any(cfg["version_file"]["path"] in p for p in stale) and any("CHANGELOG" in p for p in stale)

    ar.apply_version(cfg, tmp_path, old, new, DAY)
    cl = cfg["changelog"]
    text = (tmp_path / cl["path"]).read_text(encoding="utf-8")
    (tmp_path / cl["path"]).write_text(ar.roll_changelog(text, cl, new, DAY, [{"number": 1, "title": "x"}]), encoding="utf-8")
    assert ar.tag_mismatches(cfg, tmp_path, f"{prefix}{new}") == []

    # regex entries (supported by apply_version) are checked too; date-only ones are skipped
    (tmp_path / "about.txt").write_text(f"Version {new} (2026-01-02)\n", encoding="utf-8")
    regex_cfg = {**cfg, "files": [
        *cfg["files"],
        {"path": "about.txt", "regex": r"Version \S+", "replace": "Version {version}"},
        {"path": "about.txt", "regex": r"\(\d{4}-\d\d-\d\d\)", "replace": "({date})"},
    ]}
    assert ar.tag_mismatches(regex_cfg, tmp_path, f"{prefix}{new}") == []
    (tmp_path / "about.txt").write_text(f"Version {old} (2026-01-02)\n", encoding="utf-8")
    assert ar.tag_mismatches(regex_cfg, tmp_path, f"{prefix}{new}") == [
        f"about.txt: regex 'Version \\\\S+' matches text without {new}"
    ]


def test_release_workflow_runs_only_on_a_verified_tag():
    text = (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    on_block = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    # No push-tag or published-release trigger: those would publish without the checks below.
    assert [line.strip() for line in on_block.splitlines() if line.startswith("  ") and not line.startswith("   ")] == ["workflow_dispatch:"]
    assert "\npermissions:\n  contents: read\n" in text
    assert "cancel-in-progress: false" in text
    verify, publish = text.split("\n  verify:\n", 1)[1].split("\n  publish:\n", 1)
    assert "contents: write" not in verify and "contents: write" in publish
    assert "security-scan.yml" in verify
    assert "needs: [verify, security-gate]" in publish
    assert "ref: refs/tags/${{ steps.tag.outputs.tag }}" in verify
    assert "github.ref }}" not in text  # never falls back to a branch
    assert 'tools/auto_release.py check-tag "$TAG"' in verify
    assert '[[ "$TAG" =~ ^v[0-9]+' in verify and "grep -E" not in verify  # grep matches per line
    assert 'pytest tests/ -q -m "not browser"' in verify
    assert "moved from" in publish and "--verify-tag" in publish
    assert "tag_sha" in verify and "EVENT_SHA" in verify
    assert "needs.security-gate.outputs.commit_sha" in publish
    scan_text = (REPO_ROOT / ".github" / "workflows" / "security-scan.yml").read_text(encoding="utf-8")
    assert "persist-credentials: false" in scan_text
    assert "commit_sha" in scan_text
    assert "--validate-sbom" in scan_text
