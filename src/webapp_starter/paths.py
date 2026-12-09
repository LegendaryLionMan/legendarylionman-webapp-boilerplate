"""Portable path resolution for WebApp Starter (zero hardcoded user paths).

Works identically from editable installs, direct source execution, Windows,
macOS, Linux, and cloud devcontainers.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

PACKAGE_DIR: Path = Path(__file__).resolve().parent
SRC_DIR: Path = PACKAGE_DIR.parent


def _find_project_root() -> Path:
    """Walk upward from this file until ``pyproject.toml`` is found."""
    for parent in PACKAGE_DIR.parents:
        if (parent / "pyproject.toml").is_file():
            return parent
    return SRC_DIR.parent


REPO_ROOT: Path = Path(
    os.environ.get("WEBAPP_STARTER_ROOT") or _find_project_root()
).resolve()
SITE_DIR: Path = Path(os.environ.get("WEBAPP_STARTER_SITE_DIR") or (REPO_ROOT / "site"))
DIST_DIR: Path = Path(os.environ.get("WEBAPP_STARTER_DIST_DIR") or (REPO_ROOT / "dist"))
DOCS_DIR: Path = Path(os.environ.get("WEBAPP_STARTER_DOCS_DIR") or (REPO_ROOT / "docs"))
TOOLS_DIR: Path = REPO_ROOT / "tools"
QA_SCREENSHOTS_DIR: Path = REPO_ROOT / "qa_screenshots"


def default_temp_dir(subdir: str = "webapp-starter") -> Path:
    """Return a portable temporary working directory outside the repository."""
    path = Path(tempfile.gettempdir()) / subdir
    path.mkdir(parents=True, exist_ok=True)
    return path
