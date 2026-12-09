"""Unit tests for portable paths, optional-mmx CLI, and autonomous offline HTML bundler."""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from webapp_starter import bundler, cli, mmx, paths


def test_portable_paths_resolve_to_repo_root():
    assert (paths.REPO_ROOT / "pyproject.toml").is_file()
    assert (paths.SITE_DIR / "index.html").is_file()
    assert (paths.DOCS_DIR / "STRUCTURE-POLICY.md").is_file()
    assert paths.PROJECT_STATUS_PATH.is_file()
    assert set(paths.LIFECYCLE_DIRS.keys()) == {"00", "01", "02", "03", "04", "05"}
    tmp = paths.default_temp_dir("webapp-starter-test")
    assert tmp.is_dir()


def test_cli_status_reads_and_updates_manifest(tmp_path: Path, capsys):
    manifest = tmp_path / "project-status.json"
    manifest.write_text(
        json.dumps({"name": "Demo", "slug": "demo", "kind": "project", "stage": "00", "focus": "Init"}),
        encoding="utf-8",
    )
    rc_read = cli.main(["status", "--file", str(manifest)])
    assert rc_read == 0
    out_read = json.loads(capsys.readouterr().out)
    assert out_read["stage"] == "00"

    rc_upd = cli.main(["status", "--file", str(manifest), "--stage", "02", "--focus", "Build UI"])
    assert rc_upd == 0
    out_upd = json.loads(capsys.readouterr().out)
    assert out_upd["stage"] == "02"
    assert out_upd["focus"] == "Build UI"
    persisted = json.loads(manifest.read_text(encoding="utf-8"))
    assert persisted["stage"] == "02"
    assert persisted["focus"] == "Build UI"


def test_cli_doctor_succeeds_even_when_optional_mmx_is_absent(monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.setattr(
        cli,
        "mmx_doctor",
        lambda: {
            "optional": True,
            "installed": False,
            "cmd": "mmx",
            "version": None,
            "auth_ok": False,
            "latest_models": dict(mmx.LATEST_MODELS),
            "modalities": list(mmx.SUPPORTED_MODALITIES),
            "quota": {"general_pct": None, "video_pct": None, "interval_remains_ms": None},
        },
    )
    rc_optional = cli.main(["doctor"])
    out = json.loads(capsys.readouterr().out)
    assert rc_optional == 0
    assert out["site_ready"] is True
    assert out["mmx"]["optional"] is True
    assert out["mmx"]["installed"] is False

    rc_required = cli.main(["doctor", "--require-mmx"])
    capsys.readouterr()
    assert rc_required == 1


def test_cli_models_prints_pinned_json(capsys):
    rc = cli.main(["models"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["text"] == "MiniMax-M4"
    assert data["image"] == "MiniMax-H3-Image"
    assert data["music"] == "music-3.0"


def test_bundler_produces_zero_cdn_standalone_html(tmp_path: Path):
    out_file = tmp_path / "standalone.html"
    built = bundler.build_standalone_html(paths.SITE_DIR, out_file)
    assert built.is_file()
    html = built.read_text(encoding="utf-8")
    assert '<link rel="stylesheet" href="styles.css">' not in html
    assert '<script src="app.js"></script>' not in html
    assert 'data-inlined-from="styles.css"' in html
    assert 'data-inlined-from="app.js"' in html
    assert bundler.find_external_dependencies(html) == []


def test_bundler_rejects_external_cdn_stylesheet(tmp_path: Path):
    bad_site = tmp_path / "bad_site"
    bad_site.mkdir()
    (bad_site / "index.html").write_text(
        '<!doctype html><html><head><link rel="stylesheet" href="https://cdn.example.com/app.css"></head><body></body></html>',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="external dependencies"):
        bundler.build_standalone_html(bad_site, tmp_path / "out.html")
