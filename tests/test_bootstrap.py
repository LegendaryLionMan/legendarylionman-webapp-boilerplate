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


def _copy_repo_for_bootstrap(dest: Path) -> Path:
    ignore = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "dist", ".venv", "qa_screenshots")
    shutil.copytree(REPO_ROOT, dest, ignore=ignore)
    return dest


def test_bootstrap_rejects_invalid_slug():
    with pytest.raises(ValueError, match="Invalid --slug"):
        bootstrap.validate_slug("Bad_Slug!")


def test_bootstrap_dry_run_and_full_rename_without_mmx(tmp_path: Path):
    sandbox = _copy_repo_for_bootstrap(tmp_path / "repo")

    dry = bootstrap.bootstrap_repo(
        root=sandbox,
        name="Aura Studio",
        slug="aura-studio",
        description="Cross-device audio studio",
        dry_run=True,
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
