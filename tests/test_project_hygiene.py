"""Repository governance, multi-agent root tidiness, skill parity & security hygiene tests."""
from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import security_audit  # noqa: E402
from webapp_starter import __version__  # noqa: E402

ALLOWED_ROOT_FILES = {
    ".editorconfig",
    ".gitignore",
    "AGENTS.md",
    "CHANGELOG.md",
    "CLAUDE.md",
    "GEMINI.md",
    "LICENSE",
    "README.md",
    "SECURITY.md",
    "pyproject.toml",
}

ALLOWED_ROOT_DIRS = {
    ".agents",
    ".git",
    ".github",
    ".pytest_cache",
    ".tmp",
    ".venv",
    "__pycache__",
    "dist",
    "docs",
    "qa_screenshots",
    "site",
    "src",
    "tests",
    "tools",
    "venv",
}

EXPECTED_SKILLS = {
    "maintain-project-docs",
    "webapp-bootstrap",
    "webapp-mmx-multimodal",
    "webapp-mobile-tablet-ux",
    "webapp-qa-validation",
}


def test_required_governance_and_harness_files_exist():
    required = [
        "README.md",
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "CHANGELOG.md",
        "SECURITY.md",
        "LICENSE",
        "pyproject.toml",
        ".editorconfig",
        ".gitignore",
        ".github/copilot-instructions.md",
        ".github/CONTRIBUTING.md",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/ISSUE_TEMPLATE/bug_report.md",
        ".github/ISSUE_TEMPLATE/feature_request.md",
        ".github/workflows/ci.yml",
        "docs/TECHNICAL.md",
        "docs/USER_MANUAL.md",
        "docs/STRUCTURE-POLICY.md",
        "docs/HARNESS-RULES.md",
        "site/index.html",
        "site/styles.css",
        "site/app.js",
        "tools/branding.json",
        "tools/render_branding.py",
        "tools/qa_capture.py",
        "tools/security_audit.py",
        "tools/bootstrap.py",
        "tools/install_harness_rules.py",
    ]
    for rel in required:
        assert (REPO_ROOT / rel).is_file(), f"Missing required file: {rel}"


def test_repo_root_stays_strictly_tidy():
    """Prevent multi-agent root clutter (stray REPORT-*.md, PLAN-*.md, logs, temp scripts)."""
    unexpected: list[str] = []
    for entry in REPO_ROOT.iterdir():
        if entry.is_dir():
            if entry.name not in ALLOWED_ROOT_DIRS:
                unexpected.append(f"dir:{entry.name}")
        else:
            if entry.name not in ALLOWED_ROOT_FILES:
                unexpected.append(f"file:{entry.name}")
    assert unexpected == [], f"Unexpected root entries (see docs/STRUCTURE-POLICY.md): {unexpected}"


def test_agents_and_github_skills_are_byte_identical():
    agents_root = REPO_ROOT / ".agents" / "skills"
    github_root = REPO_ROOT / ".github" / "skills"

    agent_skills = {p.name for p in agents_root.iterdir() if p.is_dir()}
    github_skills = {p.name for p in github_root.iterdir() if p.is_dir()}

    assert agent_skills == EXPECTED_SKILLS
    assert github_skills == EXPECTED_SKILLS

    for skill in sorted(EXPECTED_SKILLS):
        a_bytes = (agents_root / skill / "SKILL.md").read_bytes()
        g_bytes = (github_root / skill / "SKILL.md").read_bytes()
        assert a_bytes == g_bytes, f"Skill drift detected between .agents and .github for {skill}"


def test_markdown_files_valid_utf8_without_nul_bytes():
    for md in REPO_ROOT.rglob("*.md"):
        if any(part in {".git", ".venv", "venv", "node_modules"} for part in md.parts):
            continue
        raw = md.read_bytes()
        assert b"\x00" not in raw, f"NUL byte found in {md}"
        raw.decode("utf-8")


def test_version_consistency_across_project_metadata():
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    branding = json.loads((REPO_ROOT / "tools" / "branding.json").read_text(encoding="utf-8"))
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    assert pyproject["project"]["version"] == __version__
    assert branding["version"] == __version__
    assert f"v{__version__}" in readme


def test_security_audit_passes_cleanly():
    assert security_audit.scan_repo(REPO_ROOT) == []
