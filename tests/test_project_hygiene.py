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
    ".git",  # Linked worktrees store the Git directory pointer in a file.
    ".gitattributes",
    ".gitignore",
    ".security-ignore.json",
    "AGENTS.md",
    "CHANGELOG.md",
    "CLAUDE.md",
    "GEMINI.md",
    "LICENSE",
    "README.md",
    "SECURITY.md",
    "project-status.json",
    "pyproject.toml",
}

ALLOWED_ROOT_DIRS = {
    ".agents",
    ".git",
    ".github",
    ".pytest_cache",
    ".tmp",
    ".venv",
    "00. Requirements",
    "01. Planning",
    "02. Implementation",
    "03. Testing",
    "04. Documentation",
    "05. Go-Live",
    "__pycache__",
    "dist",
    "qa_screenshots",
    "site",
    "src",
    "tests",
    "tools",
    "venv",
}

EXPECTED_SKILLS = {
    "boilerplate-contribute",
    "boilerplate-upgrade",
    "maintain-project-docs",
    "security-and-deps",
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
        "project-status.json",
        ".editorconfig",
        ".gitignore",
        ".github/copilot-instructions.md",
        ".github/CONTRIBUTING.md",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/ISSUE_TEMPLATE/bug_report.md",
        ".github/ISSUE_TEMPLATE/feature_request.md",
        ".github/ISSUE_TEMPLATE/boilerplate_learning.md",
        ".github/dependabot.yml",
        ".github/workflows/ci.yml",
        ".github/workflows/dependency-review.yml",
        ".github/workflows/deps-check.yml",
        ".github/workflows/fleet-check.yml",
        ".github/workflows/release.yml",
        ".github/workflows/security-scan.yml",
        ".gitattributes",
        "00. Requirements/REQUIREMENTS.md",
        "01. Planning/PLAN.md",
        "01. Planning/IDEAS.md",
        "02. Implementation/README.md",
        "02. Implementation/MODULES.md",
        "03. Testing/TESTING.md",
        "03. Testing/BUG_REPORT.md",
        "04. Documentation/TECHNICAL.md",
        "04. Documentation/USER_MANUAL.md",
        "04. Documentation/WRITING-GUIDE.md",
        "04. Documentation/VISUAL-GUIDE.md",
        "04. Documentation/GLOSSARY.md",
        "04. Documentation/STRUCTURE-POLICY.md",
        "04. Documentation/HARNESS-RULES.md",
        "04. Documentation/SKILLS.md",
        "04. Documentation/BOILERPLATE-UPGRADES.md",
        "04. Documentation/PROJECTS.md",
        "04. Documentation/header-banner.png",
        "05. Go-Live/RELEASE.md",
        "site/index.html",
        "site/styles.css",
        "site/app.js",
        "tools/branding.json",
        "tools/render_branding.py",
        "tools/qa_capture.py",
        "tools/security_audit.py",
        "tools/security_gate.py",
        "tools/deps_check.py",
        "tools/deps-policy.json",
        "tools/bootstrap.py",
        "tools/check_documentation.py",
        "tools/install_harness_rules.py",
        "tools/boilerplate_upgrade.py",
        "tools/boilerplate-manifest.json",
        "tools/siblings.json",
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
    assert unexpected == [], f"Unexpected root entries (see 04. Documentation/STRUCTURE-POLICY.md): {unexpected}"


def test_project_status_manifest_is_valid():
    status = json.loads((REPO_ROOT / "project-status.json").read_text(encoding="utf-8"))
    assert status["stage"] in {"00", "01", "02", "03", "04", "05"}
    assert status["kind"] in {"template", "project"}
    assert isinstance(status["name"], str) and status["name"].strip()
    assert isinstance(status["focus"], str) and status["focus"].strip()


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
    site_index = (REPO_ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert f"v{__version__} · " in site_index, "site/index.html release pill"
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [v{__version__}]" in changelog



def test_header_banner_corners_are_transparent():
    """The banner is a rounded card; pixels outside its corners must be see-through."""
    import pytest

    Image = pytest.importorskip("PIL.Image")
    with Image.open(REPO_ROOT / "04. Documentation" / "header-banner.png") as im:
        assert im.mode == "RGBA"
        w, h = im.size
        assert (w, h) == (2240, 720)
        for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            assert im.getpixel(xy)[3] == 0, f"opaque corner pixel at {xy}"
        assert im.getpixel((w // 2, h // 2))[3] == 255


def test_security_audit_passes_cleanly():
    assert security_audit.scan_repo(REPO_ROOT) == []
