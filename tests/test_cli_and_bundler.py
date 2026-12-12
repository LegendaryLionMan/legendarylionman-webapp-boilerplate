"""Unit tests for portable paths, optional-mmx CLI, and autonomous offline HTML bundler."""
from __future__ import annotations

import json
import re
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
    assert out["pwa_ready"] is True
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


def test_standalone_bundle_drops_the_pwa_blocks(tmp_path: Path):
    out_file = tmp_path / "standalone.html"
    html = bundler.build_standalone_html(paths.SITE_DIR, out_file).read_text(encoding="utf-8")
    assert "PWA-BEGIN" not in html and "PWA-END" not in html
    assert 'rel="manifest"' not in html
    assert "apple-touch-icon" not in html
    assert "serviceWorker" not in html


def test_site_manifest_icons_and_service_worker_are_consistent():
    manifest = json.loads((paths.SITE_DIR / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["start_url"] == "./"
    assert manifest["scope"] == "./"
    assert manifest["display"] == "standalone"
    assert manifest["theme_color"] == manifest["background_color"]

    purposes = {(icon["sizes"], icon.get("purpose", "any")) for icon in manifest["icons"]}
    assert {("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")} <= purposes
    for icon in manifest["icons"]:
        assert (paths.SITE_DIR / icon["src"]).is_file(), f"missing icon: {icon['src']}"

    index_html = (paths.SITE_DIR / "index.html").read_text(encoding="utf-8")
    assert '<link rel="manifest" href="manifest.webmanifest">' in index_html

    sw_source = (paths.SITE_DIR / "sw.js").read_text(encoding="utf-8")
    shell = re.search(r"const SHELL = \[(.*?)\];", sw_source, re.DOTALL)
    assert shell, "site/sw.js must precache a SHELL list"
    precached = re.findall(r"'([^']+)'", shell.group(1))
    assert "./" in precached and "index.html" in precached
    for rel in precached:
        if rel == "./":
            continue
        assert (paths.SITE_DIR / rel).is_file(), f"service worker precaches a missing file: {rel}"


def test_pwa_icons_have_the_declared_sizes_and_alpha():
    Image = pytest.importorskip("PIL.Image")
    manifest = json.loads((paths.SITE_DIR / "manifest.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        with Image.open(paths.SITE_DIR / icon["src"]) as im:
            width, height = im.size
            assert f"{width}x{height}" == icon["sizes"], icon["src"]
            corner_alpha = im.convert("RGBA").getpixel((0, 0))[3]
            # Maskable icons are full bleed; "any" icons keep their rounded corners see-through.
            assert corner_alpha == (255 if icon.get("purpose") == "maskable" else 0), icon["src"]


def test_local_server_serves_the_manifest_as_json():
    assert cli._LocalStaticHandler.extensions_map[".webmanifest"] == "application/manifest+json; charset=utf-8"


def test_bundler_rejects_external_cdn_stylesheet(tmp_path: Path):
    bad_site = tmp_path / "bad_site"
    bad_site.mkdir()
    (bad_site / "index.html").write_text(
        '<!doctype html><html><head><link rel="stylesheet" href="https://cdn.example.com/app.css"></head><body></body></html>',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="external dependencies"):
        bundler.build_standalone_html(bad_site, tmp_path / "out.html")
