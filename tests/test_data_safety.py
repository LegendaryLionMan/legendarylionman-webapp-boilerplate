"""Data-safety regressions: bootstrap, project-status updates, harness rules and audit output.

Every case runs in ``tmp_path`` (a disposable copy of the template or a fake home directory)
and compares whole-file bytes or a full hash inventory, so "nothing changed" means exactly that.
"""
from __future__ import annotations

import ast
import hashlib
import json
import shutil
import sys
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import bootstrap, install_harness_rules, security_audit  # noqa: E402
from webapp_starter import cli  # noqa: E402

# Assembled at runtime: bootstrap renames the literal template names in this file.
TEMPLATE_PACKAGE = "webapp" + "_starter"
TEMPLATE_SLUG = "webapp" + "-starter"
TEMPLATE_ONLY = pytest.mark.skipif(
    not (REPO_ROOT / "src" / TEMPLATE_PACKAGE).is_dir(),
    reason="needs the pristine boilerplate checkout (this is a generated project)",
)


def _template_copy(dest: Path) -> Path:
    ignore = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "dist", ".venv", "qa_screenshots", ".tmp")
    shutil.copytree(REPO_ROOT, dest, ignore=ignore)
    return dest


def _inventory(root: Path) -> dict[str, str]:
    """Path -> sha256 of every file, plus every directory (so a moved/added folder shows)."""
    out: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        out[rel] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "<dir>"
    return out


# --------------------------------------------------------------------------- B02 bootstrap preflight
@TEMPLATE_ONLY
def test_bootstrap_refuses_an_occupied_package_directory_without_touching_anything(tmp_path: Path):
    repo = _template_copy(tmp_path / "repo")
    (repo / "src" / "ocean").mkdir()
    (repo / "src" / "ocean" / "notes.txt").write_text("keep me\n", encoding="utf-8")
    before = _inventory(repo)
    with pytest.raises(bootstrap.BootstrapError, match="src/ocean"):
        bootstrap.bootstrap_repo(root=repo, name="Ocean", slug="ocean", description="d", resolve_revision=False)
    assert _inventory(repo) == before


@TEMPLATE_ONLY
def test_bootstrap_refuses_a_second_run_on_an_initialized_project(tmp_path: Path):
    repo = _template_copy(tmp_path / "repo")
    bootstrap.bootstrap_repo(root=repo, name="Ocean", slug="ocean", description="d", resolve_revision=False)
    before = _inventory(repo)
    with pytest.raises(bootstrap.BootstrapError, match="already initialized"):  # the template package is gone
        bootstrap.bootstrap_repo(root=repo, name="Reef", slug="reef", description="d", resolve_revision=False)
    assert _inventory(repo) == before


@TEMPLATE_ONLY
@pytest.mark.parametrize(
    "change",
    [
        {"kind": "project"},  # a project that kept a package named like the template's
        {"boilerplate": {"repo": "o/r", "version": "1.1.0", "revision": "abc"}},  # lineage recorded
    ],
)
def test_bootstrap_refuses_a_checkout_whose_status_is_not_the_templates(tmp_path: Path, change: dict):
    repo = _template_copy(tmp_path / "repo")
    status = json.loads((repo / "project-status.json").read_text(encoding="utf-8"))
    (repo / "project-status.json").write_text(json.dumps({**status, **change}, indent=2) + "\n", encoding="utf-8")
    before = _inventory(repo)
    with pytest.raises(bootstrap.BootstrapError, match="not the boilerplate's template status"):
        bootstrap.bootstrap_repo(root=repo, name="Reef", slug="reef", description="d", resolve_revision=False)
    assert _inventory(repo) == before


@TEMPLATE_ONLY
def test_bootstrap_carries_binary_package_files_over(tmp_path: Path):
    repo = _template_copy(tmp_path / "repo")
    blob = bytes(range(256))  # not UTF-8
    (repo / "src" / ("webapp" + "_starter") / "data.bin").write_bytes(blob)
    bootstrap.bootstrap_repo(root=repo, name="Ocean", slug="ocean", description="d", resolve_revision=False)
    assert (repo / "src" / "ocean" / "data.bin").read_bytes() == blob


@TEMPLATE_ONLY
def test_bootstrap_reports_a_failed_banner_without_claiming_a_rollback(tmp_path: Path, monkeypatch, capsys):
    repo = _template_copy(tmp_path / "repo")
    (repo / "tools" / "render_branding.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
    rc = bootstrap.main(["--root", str(repo), "--name", "Ocean", "--slug", "ocean", "--render-banner"])
    assert rc == 1
    assert (repo / "src" / "ocean" / "__init__.py").is_file()  # the project stays initialized
    printed = capsys.readouterr()
    assert json.loads(printed.out)["banner_error"]
    assert "render_branding.py" in printed.err


@pytest.mark.parametrize("user", ["-alice", "alice-", "al--ice", "a" * 40, "al ice", ""])
def test_bootstrap_rejects_invalid_github_logins(user: str):
    with pytest.raises(ValueError, match="github-user"):
        bootstrap.validate_github_user(user)


@pytest.mark.parametrize("user", ["a", "LegendaryLionMan", "dev-ops-2", "a" * 39])
def test_bootstrap_accepts_valid_github_logins(user: str):
    assert bootstrap.validate_github_user(user) == user


@TEMPLATE_ONLY
def test_bootstrap_dry_run_writes_nothing(tmp_path: Path):
    repo = _template_copy(tmp_path / "repo")
    before = _inventory(repo)
    result = bootstrap.bootstrap_repo(
        root=repo, name="Harbor studio", slug="harbor-studio", description="d", dry_run=True, resolve_revision=False,
    )
    assert result["dry_run"] is True and result["touched_count"] > 10
    assert _inventory(repo) == before


@TEMPLATE_ONLY
def test_bootstrap_rolls_back_every_write_after_a_mid_write_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    repo = _template_copy(tmp_path / "repo")
    before = _inventory(repo)
    real_write = bootstrap._write_bytes
    calls = {"n": 0}

    def flaky_write(path: Path, data: bytes) -> None:
        calls["n"] += 1
        if calls["n"] == 12:
            raise OSError("disk full (simulated)")
        real_write(path, data)

    monkeypatch.setattr(bootstrap, "_write_bytes", flaky_write)
    with pytest.raises(OSError, match="simulated"):
        bootstrap.bootstrap_repo(root=repo, name="Harbor studio", slug="harbor-studio", description="d", resolve_revision=False)
    assert calls["n"] > 12  # the 11 written files were restored through the same writer
    assert _inventory(repo) == before


# --------------------------------------------------------------------------- B03 metadata
@TEMPLATE_ONLY
def test_bootstrap_accepts_quoted_names_and_unicode_descriptions(tmp_path: Path):
    repo = _template_copy(tmp_path / "repo")
    name, description = 'My "Blue" App', "Grüezi Zürich — a \\ backslash & <tag>"
    bootstrap.bootstrap_repo(root=repo, name=name, slug="blue-app", description=description, resolve_revision=False)

    manifest = json.loads((repo / "site" / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["name"] == name and manifest["description"] == description
    assert json.loads((repo / "project-status.json").read_text(encoding="utf-8"))["name"] == name
    assert json.loads((repo / "tools" / "branding.json").read_text(encoding="utf-8"))["description"] == description
    pyproject = tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["description"] == description

    init_py = (repo / "src" / "blue_app" / "__init__.py").read_text(encoding="utf-8")
    module = ast.parse(init_py)
    values = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in module.body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    }
    assert values["APP_NAME"] == name
    for py in (repo / "src" / "blue_app").glob("*.py"):
        ast.parse(py.read_text(encoding="utf-8"))  # every module still parses

    html = (repo / "site" / "index.html").read_text(encoding="utf-8")
    assert "My &quot;Blue&quot; App" in html
    assert 'My "Blue" App' not in html


@pytest.mark.parametrize(
    "slug",
    ["ocean-", "ocean--reef", "-ocean", "Ocean", "o", "json", "class", TEMPLATE_SLUG, "x" * 60],
)
def test_bootstrap_rejects_invalid_or_unsafe_slugs(slug: str):
    with pytest.raises(ValueError):
        bootstrap.validate_slug(slug)


@pytest.mark.parametrize("slug", ["ocean", "harbor-studio", "a1-b2"])
def test_bootstrap_accepts_valid_slugs(slug: str):
    assert bootstrap.validate_slug(slug) == slug


@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "1.0.0-", "01.0.0", "1.0.0.0"])
def test_bootstrap_rejects_invalid_versions(version: str):
    with pytest.raises(ValueError):
        bootstrap.validate_version(version)


@pytest.mark.parametrize("name", ["", "   ", "Line\nbreak", "Tab\there", "End */ comment", "x" * 81])
def test_bootstrap_rejects_unusable_names(name: str):
    with pytest.raises(ValueError):
        bootstrap.validate_name(name)


@TEMPLATE_ONLY
def test_bootstrap_rejects_invalid_input_before_writing(tmp_path: Path):
    repo = _template_copy(tmp_path / "repo")
    before = _inventory(repo)
    with pytest.raises(ValueError):
        bootstrap.bootstrap_repo(root=repo, name="Ocean", slug="ocean-", description="d", resolve_revision=False)
    with pytest.raises(ValueError):
        bootstrap.bootstrap_repo(root=repo, name="Ocean", slug="ocean", description="d", version="1.0", resolve_revision=False)
    assert _inventory(repo) == before


# --------------------------------------------------------------------------- B09 status file
def _status_args(path: Path, *extra: str) -> list[str]:
    return ["status", "--file", str(path), *extra]


@pytest.mark.parametrize(
    "payload",
    [
        b'{"name": "x", "stage": ',  # malformed JSON
        b"[1, 2, 3]\n",  # not an object
        b'{"name": "x", "slug": "x", "kind": "project", "stage": "09", "focus": ""}\n',  # bad stage
        b'{"name": 5, "slug": "x", "kind": "project", "stage": "01", "focus": ""}\n',  # wrong type
        b"{}\n",  # required keys missing
        b'{"name": "x", "stage": "01"}\n',  # slug missing
        b"\xff\xfe not utf-8",  # unreadable
    ],
)
def test_status_update_refuses_invalid_files_and_keeps_their_bytes(tmp_path: Path, payload: bytes, capsys):
    path = tmp_path / "project-status.json"
    path.write_bytes(payload)
    assert cli.main(_status_args(path, "--stage", "03")) == 1
    assert path.read_bytes() == payload
    assert "project-status.json" in capsys.readouterr().err
    assert cli.main(_status_args(path)) == 1  # a plain read fails too, instead of showing defaults
    assert path.read_bytes() == payload


def test_status_update_keeps_unknown_keys_and_lineage(tmp_path: Path):
    path = tmp_path / "project-status.json"
    original = {
        "name": "Reef", "slug": "reef", "kind": "project", "stage": "02", "focus": "x",
        "boilerplate": {"repo": "o/r", "version": "1.1.0", "revision": "abc"}, "custom": [1, 2],
    }
    path.write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")
    assert cli.main(_status_args(path, "--stage", "03")) == 0
    updated = json.loads(path.read_text(encoding="utf-8"))
    assert updated == {**original, "stage": "03"}
    assert not list(tmp_path.glob("*.tmp")), "atomic write leaves no temp file"


def test_status_reports_a_failed_write_and_leaves_no_temp_file(tmp_path: Path, monkeypatch, capsys):
    path = tmp_path / "project-status.json"
    original = b'{"name": "Reef", "slug": "reef", "stage": "02"}\n'
    path.write_bytes(original)

    def fail(src, dst):
        raise PermissionError("locked")

    monkeypatch.setattr(cli.os, "replace", fail)
    assert cli.main(_status_args(path, "--stage", "03")) == 1
    assert "could not be written" in capsys.readouterr().err
    assert path.read_bytes() == original
    assert sorted(p.name for p in tmp_path.iterdir()) == ["project-status.json"]


def test_status_creates_a_missing_file_only_when_asked_to_update(tmp_path: Path):
    path = tmp_path / "project-status.json"
    assert cli.main(_status_args(path)) == 0
    assert not path.exists()
    assert cli.main(_status_args(path, "--stage", "01")) == 0
    assert json.loads(path.read_text(encoding="utf-8"))["stage"] == "01"


# --------------------------------------------------------------------------- B11 harness rules
@pytest.mark.parametrize(
    "original",
    [
        b"# Notes\n\n\n    indented line   \nlast line\n",
        b"# Notes\r\n\r\n\r\n  keep  \r\nlast\r\n",
        b"\xef\xbb\xbf# BOM file\nGr\xc3\xbcezi Z\xc3\xbcrich\n",
        b"no final newline",
        b"# Classic Mac\rline two\r",  # lone CR line endings
        b"",
    ],
)
def test_harness_rules_round_trip_is_byte_identical(tmp_path: Path, original: bytes):
    home = tmp_path / "home"
    target = home / ".claude" / "CLAUDE.md"
    target.parent.mkdir(parents=True)
    target.write_bytes(original)

    rc, _ = install_harness_rules.install_rules(home=home)
    assert rc == 0
    installed = target.read_bytes()
    assert installed.startswith(original.rstrip(b"\r\n") if original else b"")
    assert install_harness_rules.START_MARKER.encode() in installed
    if b"\r\n" in original:
        assert b"\n" not in installed.replace(b"\r\n", b"")  # the block follows the file's line endings
    elif b"\r" in original:
        assert b"\n" not in installed  # lone CR stays lone CR

    rc, _ = install_harness_rules.install_rules(home=home)  # second install: no change
    assert rc == 0 and target.read_bytes() == installed

    rc, _ = install_harness_rules.install_rules(home=home, uninstall=True)
    assert rc == 0
    assert target.read_bytes() == original


def test_harness_rules_update_touches_only_the_block(tmp_path: Path):
    home = tmp_path / "home"
    target = home / ".claude" / "CLAUDE.md"
    target.parent.mkdir(parents=True)
    head = b"  before   \n\n\n"
    tail = b"\n\n   after  \n"
    stale = (install_harness_rules.START_MARKER + "\nold rules\n" + install_harness_rules.END_MARKER).encode()
    target.write_bytes(head + stale + tail)
    rc, _ = install_harness_rules.install_rules(home=home)
    assert rc == 0
    data = target.read_bytes()
    assert data.startswith(head) and data.endswith(tail) and b"old rules" not in data


@pytest.mark.parametrize(
    "body",
    [
        "{start}\nrules\n",  # no end marker
        "rules\n{end}\n",  # no start marker
        "{start}\na\n{end}\n{start}\nb\n{end}\n",  # duplicate block
        "{end}\nrules\n{start}\n",  # reversed
    ],
)
def test_harness_rules_refuse_broken_or_duplicate_markers(tmp_path: Path, body: str):
    home = tmp_path / "home"
    target = home / ".claude" / "CLAUDE.md"
    target.parent.mkdir(parents=True)
    original = body.format(start=install_harness_rules.START_MARKER, end=install_harness_rules.END_MARKER).encode()
    target.write_bytes(original)
    for kwargs in ({}, {"uninstall": True}, {"check_only": True}):
        rc, report = install_harness_rules.install_rules(home=home, **kwargs)
        assert rc == 1
        assert report["claude_code"].startswith("error")
        assert target.read_bytes() == original


# --------------------------------------------------------------------------- B18 audit redaction
def test_security_audit_reports_location_but_never_the_matched_text(tmp_path: Path, capsys):
    token = "ghp_" + "Z" * 30  # synthetic, assembled at runtime
    user_path = "C:" + "\\" + "Users" + "\\" + "jdoe" + "\\" + "project"
    (tmp_path / "leak.txt").write_text(f"token = {token}\npath = {user_path}\nclean line\n", encoding="utf-8")
    findings = security_audit.scan_repo(tmp_path)
    assert [(f["file"], f["line"], f["rule"]) for f in findings] == [
        ("leak.txt", 1, "api_key_or_token"),
        ("leak.txt", 2, "hardcoded_windows_user_path"),
    ]
    assert all(set(f) == {"file", "line", "rule"} for f in findings)
    assert security_audit.main(["--root", str(tmp_path)]) == 1
    printed = capsys.readouterr()
    for secret in (token, "ZZZZ", "jdoe", user_path):
        assert secret not in printed.out and secret not in printed.err
    assert "leak.txt:1" in printed.out and "leak.txt:2" in printed.out


@pytest.mark.parametrize("user", ["<user>", "alice", "runner", "username"])
def test_security_audit_has_no_false_positive_on_placeholders(tmp_path: Path, user: str):
    placeholder = "C:" + "\\" + "Users" + "\\" + user + "\\" + "app"
    (tmp_path / "doc.md").write_text(f"Example: {placeholder} and sk-short\n", encoding="utf-8")
    assert security_audit.scan_repo(tmp_path) == []


def test_security_audit_allowlist_is_what_keeps_placeholder_users_quiet(tmp_path: Path, monkeypatch):
    path = "C:" + "\\" + "Users" + "\\" + "alice" + "\\" + "app"
    (tmp_path / "doc.md").write_text(f"Example: {path}\n", encoding="utf-8")
    monkeypatch.setattr(security_audit, "ALLOWED_PLACEHOLDER_USERS", set())
    assert [f["rule"] for f in security_audit.scan_repo(tmp_path)] == ["hardcoded_windows_user_path"]


def test_security_audit_has_a_fixed_label_for_every_rule():
    rules = {rule for rule, _ in security_audit.CONTENT_PATTERNS} | {rule for rule, _ in security_audit.PATH_PATTERNS}
    assert rules == set(security_audit.RULE_LABELS)
    line = security_audit.format_finding({"file": "a.txt", "line": 3, "rule": "private_key_block"})
    assert line == "  [private_key_block (PEM private key)] a.txt:3"
