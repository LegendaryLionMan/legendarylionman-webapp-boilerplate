"""Unit tests for tools/bootstrap.py and tools/install_harness_rules.py."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import bootstrap, install_harness_rules, security_audit  # noqa: E402

# Assembled at runtime: bootstrap renames the literal template names in this file.
TEMPLATE_PACKAGE = "webapp" + "_starter"
UPSTREAM_REPO = "LegendaryLionMan/legendarylionman-" + "webapp-boilerplate"
STATUS = json.loads((REPO_ROOT / "project-status.json").read_text(encoding="utf-8"))
IS_TEMPLATE = STATUS.get("kind") == "template" and (REPO_ROOT / "src" / TEMPLATE_PACKAGE).is_dir()
TEMPLATE_ONLY = pytest.mark.skipif(not IS_TEMPLATE, reason="bootstraps the pristine boilerplate; this is a generated project")
PROJECT_ONLY = pytest.mark.skipif(IS_TEMPLATE, reason="checks a generated project")


def _copy_repo_for_bootstrap(dest: Path) -> Path:
    ignore = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "dist", ".venv", "qa_screenshots")
    shutil.copytree(REPO_ROOT, dest, ignore=ignore)
    return dest


def test_bootstrap_rejects_invalid_slug():
    with pytest.raises(ValueError, match="Invalid --slug"):
        bootstrap.validate_slug("Bad_Slug!")


@TEMPLATE_ONLY
def test_bootstrap_dry_run_and_full_rename_without_mmx(tmp_path: Path):
    sandbox = _copy_repo_for_bootstrap(tmp_path / "repo")

    dry = bootstrap.bootstrap_repo(
        root=sandbox,
        name="Aura Studio",
        slug="aura-studio",
        description="Cross-device audio studio",
        dry_run=True,
        resolve_revision=False,
    )
    assert dry["package"] == "aura_studio"
    assert (sandbox / "src" / "webapp_starter").is_dir()
    assert not (sandbox / "src" / "aura_studio").exists()

    applied = bootstrap.bootstrap_repo(
        root=sandbox,
        name="Aura Studio",
        slug="aura-studio",
        description="Cross-device audio studio",
        github_user="TestOrg",
        version="0.1.0",
        without_mmx=True,
        dry_run=False,
        resolve_revision=False,
    )
    assert applied["package"] == "aura_studio"
    assert (sandbox / "src" / "aura_studio" / "cli.py").is_file()
    assert not (sandbox / "src" / "webapp_starter").exists()

    pyproject_text = (sandbox / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "aura-studio"' in pyproject_text
    assert 'version = "0.1.0"' in pyproject_text
    assert 'aura-studio = "aura_studio.cli:main"' in pyproject_text
    assert "TestOrg/aura-studio" in pyproject_text

    index_html = (sandbox / "site" / "index.html").read_text(encoding="utf-8")
    assert 'data-mmx-enabled="false"' in index_html
    assert "Aura Studio" in index_html
    # Project onboarding only: no template checklist step or bootstrap button, own description and version.
    assert "template-only" not in index_html and "copy-bootstrap-btn" not in index_html
    assert "tools/bootstrap.py" not in index_html
    assert '<meta name="description" content="Cross-device audio studio">' in index_html
    assert '<span class="brand-meta">v0.1.0 · ' in index_html
    assert "mmx 1.0.31+" in index_html  # other version-like text is left alone

    readme = (sandbox / "README.md").read_text(encoding="utf-8")
    assert '<h1 align="center">Aura Studio</h1>' in readme
    assert "Cross-device audio studio" in readme
    assert "WebApp Boilerplate</h1>" not in readme
    assert "### 1. Set Up This Project" in readme
    assert "Create a New App from This Template" not in readme
    assert "tools/bootstrap.py --name" not in readme
    assert "--template TestOrg/aura-studio" not in readme
    assert 'href="https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate"' in readme

    changelog = (sandbox / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.index("## [Unreleased]") < changelog.index("## [v0.1.0]")

    branding = json.loads((sandbox / "tools" / "branding.json").read_text(encoding="utf-8"))
    assert branding["title_white"] == "AURA"
    assert branding["title_gold"] == "STUDIO"
    assert branding["version"] == "0.1.0"

    status = json.loads((sandbox / "project-status.json").read_text(encoding="utf-8"))
    assert status["name"] == "Aura Studio"
    assert status["slug"] == "aura-studio"
    assert status["kind"] == "project"
    assert status["stage"] == "00"

    bug_report = (sandbox / "03. Testing" / "BUG_REPORT.md").read_text(encoding="utf-8")
    assert "<!-- project-bug-log -->" in bug_report
    assert "*(No open findings.)*" in bug_report

    testing_doc = (sandbox / "03. Testing" / "TESTING.md").read_text(encoding="utf-8")
    assert "Bootstrapped `aura-studio` v0.1.0" in testing_doc

    assert security_audit.scan_repo(sandbox) == []


def test_security_audit_catches_escaped_and_forward_slash_windows_paths(tmp_path: Path):
    # Built at runtime so this test file itself stays free of personal-looking paths.
    def path_with(sep: str, user: str) -> str:
        return "C:" + sep + "Users" + sep + user + sep + "app"

    lines = [
        path_with("\\\\", "jdoe"),  # escaped backslashes, as written in Python or JSON source
        path_with("\\", "jdoe"),  # single backslashes
        path_with("/", "jdoe"),  # forward slashes
        path_with("\\\\", "<user>"),  # documentation placeholder: allowed
    ]
    (tmp_path / "sample.py").write_text("\n".join(f'p = "{line}"' for line in lines) + "\n", encoding="utf-8")
    findings = security_audit.scan_repo(tmp_path)
    assert [(f["line"], f["rule"]) for f in findings] == [
        (1, "hardcoded_windows_user_path"),
        (2, "hardcoded_windows_user_path"),
        (3, "hardcoded_windows_user_path"),
    ]


@TEMPLATE_ONLY
def test_bootstrap_records_lineage_and_drops_the_sibling_showcase(tmp_path: Path):
    sandbox = _copy_repo_for_bootstrap(tmp_path / "repo")
    template_version = bootstrap._template_version(sandbox)
    revision = "0123456789abcdef0123456789abcdef01234567"
    bootstrap.bootstrap_repo(
        root=sandbox, name="Aura Studio", slug="aura-studio", description="d",
        github_user="TestOrg", upstream_revision=revision,
    )
    status = json.loads((sandbox / "project-status.json").read_text(encoding="utf-8"))
    assert status["boilerplate"] == {
        "repo": "LegendaryLionMan/legendarylionman-webapp-boilerplate",
        "version": template_version,
        "revision": revision,
        "synced_at": status["boilerplate"]["synced_at"],
        "verified": True,
        "source_revision": revision,
    }
    assert status["github"]["repository"] == "TestOrg/aura-studio"

    readme = (sandbox / "README.md").read_text(encoding="utf-8")
    assert "Built with This Boilerplate" not in readme
    assert "siblings:start" not in readme
    assert "Boilerplate Lineage & Upgrades" in readme
    assert json.loads((sandbox / "tools" / "siblings.json").read_text(encoding="utf-8"))["siblings"] == []

    # Files that name the upstream boilerplate on purpose keep it.
    engine = (sandbox / "tools" / "boilerplate_upgrade.py").read_text(encoding="utf-8")
    assert 'DEFAULT_REPO = "LegendaryLionMan/legendarylionman-webapp-boilerplate"' in engine
    assert 'TEMPLATE_PACKAGE = "webapp_starter"' in engine


def test_install_harness_rules_is_idempotent_non_destructive_and_reversible(tmp_path: Path):
    fake_home = tmp_path / "home"
    claude_md = fake_home / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir(parents=True, exist_ok=True)
    claude_md.write_text("# My Personal Notes\nKeep these intact.\n", encoding="utf-8")

    # Install across all default harnesses
    rc, report = install_harness_rules.install_rules(home=fake_home)
    assert rc == 0
    assert "installed" in report["antigravity_gemini"]
    assert "installed" in report["claude_code"]
    assert "installed" in report["codex"]
    assert "installed" in report["opencode"]
    assert "installed" in report["kilocode"]
    assert "hermes" not in report

    # Existing personal content is preserved
    merged = claude_md.read_text(encoding="utf-8")
    assert "# My Personal Notes" in merged
    assert "Keep these intact." in merged
    assert install_harness_rules.START_MARKER in merged

    # Second run is a no-op (idempotent) and --check passes
    rc2, report2 = install_harness_rules.install_rules(home=fake_home)
    assert rc2 == 0
    assert all(v.startswith("up_to_date") for v in report2.values())

    rc_check, _ = install_harness_rules.install_rules(home=fake_home, check_only=True)
    assert rc_check == 0

    # Uninstall removes only the delimited block, leaving user notes intact
    rc_un, _ = install_harness_rules.install_rules(home=fake_home, uninstall=True)
    assert rc_un == 0
    restored = claude_md.read_text(encoding="utf-8")
    assert "# My Personal Notes" in restored
    assert install_harness_rules.START_MARKER not in restored


@PROJECT_ONLY
def test_generated_project_identity_is_consistent():
    """In a generated project: one package, matching the slug, with lineage and an empty registry."""
    slug = STATUS["slug"]
    package = slug.replace("-", "_")
    assert STATUS["kind"] == "project"
    assert (REPO_ROOT / "src" / package / "__init__.py").is_file()
    assert not (REPO_ROOT / "src" / TEMPLATE_PACKAGE).exists()
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'name = "{slug}"' in pyproject
    assert STATUS.get("boilerplate", {}).get("repo") == UPSTREAM_REPO
    siblings = json.loads((REPO_ROOT / "tools" / "siblings.json").read_text(encoding="utf-8"))
    assert siblings["siblings"] == []
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Create a New App from This Template" not in readme
    with pytest.raises(bootstrap.BootstrapError, match="already initialized"):
        bootstrap.bootstrap_repo(root=REPO_ROOT, name="Again", slug="again-app", description="d", dry_run=True)


def _git_repo(path: Path, origin: str | None) -> str:
    import subprocess

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
            cwd=path, capture_output=True, text=True, check=True,
        ).stdout.strip()

    path.mkdir(parents=True)
    git("init", "-q")
    (path / "a.txt").write_text("a\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "a")
    head = git("rev-parse", "HEAD")
    if origin:
        git("remote", "add", "origin", origin)
        git("update-ref", "refs/remotes/origin/main", head)  # as after `git clone`
    return head


def test_bootstrap_source_is_verified_only_for_a_clone_of_the_boilerplate(tmp_path: Path):
    no_git = tmp_path / "plain"
    no_git.mkdir()
    assert bootstrap.resolve_source(no_git, "1.1.0", resolve_revision=False) == {
        "revision": None, "verified": False, "source_revision": None,
    }

    clone = tmp_path / "clone"
    head = _git_repo(clone, f"https://github.com/{UPSTREAM_REPO}.git")
    assert bootstrap.resolve_source(clone, "1.1.0", resolve_revision=False) == {
        "revision": head, "verified": True, "source_revision": head,
    }

    # "Use this template" / a fork: HEAD is the new repository's own commit, never a stand-in.
    copy = tmp_path / "copy"
    copy_head = _git_repo(copy, "git@github.com:SomeOrg/my-app.git")
    assert bootstrap.resolve_source(copy, "1.1.0", resolve_revision=False) == {
        "revision": None, "verified": False, "source_revision": copy_head,
    }

    # A clone with a local commit that is not on any upstream branch.
    import subprocess
    (clone / "b.txt").write_text("b\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=clone, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
         "commit", "-q", "-m", "local"], cwd=clone, check=True,
    )
    local = bootstrap.resolve_source(clone, "1.1.0", resolve_revision=False)
    assert local["verified"] is False and local["revision"] is None and local["source_revision"] != head


@TEMPLATE_ONLY
def test_bootstrap_of_an_unproven_copy_records_an_unverified_lineage(tmp_path: Path):
    sandbox = _copy_repo_for_bootstrap(tmp_path / "repo")  # no .git: like a downloaded archive
    result = bootstrap.bootstrap_repo(root=sandbox, name="Aura Studio", slug="aura-studio", description="d", resolve_revision=False)
    assert result["boilerplate_verified"] is False and result["boilerplate_revision"] is None
    lineage = json.loads((sandbox / "project-status.json").read_text(encoding="utf-8"))["boilerplate"]
    assert lineage["verified"] is False and lineage["revision"] is None
    assert lineage["version"] == bootstrap._template_version(REPO_ROOT)


def test_template_only_blocks_are_removed_with_or_without_a_final_newline():
    block = "<!-- template-only:start -->\n<p>x</p>\n<!-- template-only:end -->"
    assert bootstrap._TEMPLATE_ONLY_RE.sub("", f"a\n  {block}\nb\n") == "a\nb\n"
    assert bootstrap._TEMPLATE_ONLY_RE.sub("", f"a\n{block}") == "a\n"
    assert bootstrap._TEMPLATE_ONLY_RE.sub("", f"a\r\n{block}\r\nb") == "a\r\nb"
