"""Unit tests for portable paths, optional-mmx CLI, and autonomous offline HTML bundler."""
from __future__ import annotations

import json
import shutil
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


# --------------------------------------------------------------------------- B08: the offline bundle's supported subset


def _site(tmp_path: Path, index_body: str, files: dict[str, bytes | str] | None = None) -> Path:
    site = tmp_path / "site"
    site.mkdir(exist_ok=True)
    (site / "index.html").write_text(f"<!doctype html><html><head>{index_body}</head><body><p>x</p></body></html>", encoding="utf-8")
    for rel, content in (files or {}).items():
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
    return site


PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000")


def test_bundler_inlines_any_attribute_order_and_keeps_media_and_module(tmp_path: Path):
    site = _site(
        tmp_path,
        '<link href="css/main.css?v=3" media="print" rel="stylesheet">'
        '<link rel="stylesheet" href="screen.css" media="all">'
        '<script type="module" src="app.mjs?v=1"></script>'
        '<script data-role="boot" src="boot.js"></script>',
        {
            "css/main.css": ".badge { background: url('../img/badge.png'); } .x { background: url(#grad) }",
            "screen.css": "body { color: red }",
            "img/badge.png": PNG,
            "app.mjs": "export const answer = 42;\n",
            "boot.js": "window.booted = true;",
        },
    )
    html = bundler.build_standalone_html(site, tmp_path / "out.html").read_text(encoding="utf-8")
    assert '<style data-inlined-from="css/main.css?v=3" media="print">' in html
    assert '<style data-inlined-from="screen.css">' in html  # media="all" is the default
    assert "url(\"data:image/png;base64," in html and "badge.png" not in html.replace('data-inlined-from="css/main.css?v=3"', "")
    assert "url(#grad)" in html
    assert '<script data-inlined-from="app.mjs?v=1" type="module">' in html and "export const answer" in html
    assert '<script data-inlined-from="boot.js" data-role="boot">' in html
    assert bundler.find_unbundled_references(html) == []


@pytest.mark.parametrize(
    "head,files,match",
    [
        ('<script src="//cdn.example.com/x.js"></script>', {}, "external"),
        ('<link rel="stylesheet" href="a.css">', {"a.css": "@import 'b.css';"}, "@import"),
        ('<link rel="stylesheet" href="a.css">', {"a.css": '@import url("https://cdn.example.com/f.css");'}, "external|@import"),
        ('<link rel="stylesheet" href="a.css">', {"a.css": "body { background: url(https://cdn.example.com/bg.png) }"}, "external"),
        ('<link rel="stylesheet" href="a.css">', {"a.css": "body { background: url(//cdn.example.com/bg.png) }"}, "external"),
        ('<img src="a.png" srcset="a.png 1x, b.png 2x">', {"a.png": PNG, "b.png": PNG}, "srcset"),
        ('<link rel="preload" href="font.woff2" as="font">', {"font.woff2": b"x"}, "still references"),
        ('<script src="late.js" defer></script>', {"late.js": "1"}, "defer/async"),
        ('<style>@import "x.css";</style>', {}, "@import"),
        ('<div style="background:url(pic.png)"></div>', {"pic.png": PNG}, "still references"),
        ('<video poster="p.png"><source src="v.mp4"></video>', {"p.png": PNG, "v.mp4": b"x"}, "still references"),
        ('<script>navigator.serviceWorker.register("sw.js")</script>', {}, "service worker"),
        # a quoted '>' must not cut the tag short and hide the reference after it
        ("<img alt='2 > 1' src='https://cdn.example.com/a.png'>", {}, "external"),
        ('<div title="a>b" style="background:url(pic.png)"></div>', {"pic.png": PNG}, "still references"),
        # inlined code must be self-contained
        ('<script type="module" src="m.mjs"></script>', {"m.mjs": "import { x } from './dep.js';\nx();"}, "import"),
        ('<script type="module" src="m.mjs"></script>', {"m.mjs": "import './side.js';"}, "import"),
        ('<script src="c.js"></script>', {"c.js": "import('./lazy.js').then(m => m.go());"}, "import"),
        ('<script type="module">export * from "./re.js";</script>', {}, "import"),
        # stylesheets whose meaning inlining would change
        ('<link rel="alternate stylesheet" title="Dark" href="dark.css">', {"dark.css": "body{}"}, "alternate or disabled"),
        ('<link rel="stylesheet" href="a.css" disabled>', {"a.css": "body{}"}, "alternate or disabled"),
        # fetches the old scan did not see
        ('<a href="#top" style="background:url(pic.png)">t</a>', {"pic.png": PNG}, "still references"),
        ('<a href="#top" ping="https://tracker.example/">t</a>', {}, "still references"),
        ('<svg><use xlink:href="sprite.svg#i"></use></svg>', {"sprite.svg": "<svg/>"}, "still references"),
        ('<meta http-equiv="refresh" content="0; url=https://example.com/">', {}, "still references"),
        ('<meta http-equiv="refresh" content="5;URL=\'next.html\'">', {}, "still references"),
        ("<style>.a { background: image-set('pic.png' 1x) }</style>", {"pic.png": PNG}, "image-set"),
        ('<link rel="stylesheet" href="a.css">', {"a.css": '.a{background:-webkit-image-set("p.png" 1x)}', "p.png": PNG}, "image-set"),
    ],
)
def test_bundler_refuses_what_it_cannot_make_offline(tmp_path: Path, head: str, files: dict, match: str):
    site = _site(tmp_path, head, files)
    with pytest.raises(ValueError, match=match):
        bundler.build_standalone_html(site, tmp_path / "out.html")
    assert not (tmp_path / "out.html").exists()


def test_bundler_leaves_markup_inside_code_and_text_alone(tmp_path: Path):
    js = 'el.innerHTML = "<img src=\'icon.png\'>"; // <link rel="stylesheet" href="x.css">\n'
    site = _site(
        tmp_path,
        '<title>a <img src="t.png"> b</title>'
        '<!-- <img src="old.png"> -->'
        '<link rel="stylesheet" title="Main" id="main-css" href="a.css">'
        "<img alt='2 > 1' src='icon.png'>"
        '<script src="app.js"></script>'
        "<script type=\"module\">const m = await import('data:text/javascript,export default 1');</script>",
        {"a.css": ".a{background:image-set(url(icon.png) 1x)}", "icon.png": PNG, "app.js": js},
    )
    html = bundler.build_standalone_html(site, tmp_path / "out.html").read_text(encoding="utf-8")
    assert js.strip() in html  # the JavaScript string kept its quotes: not rewritten as markup
    assert '<title>a <img src="t.png"> b</title>' in html and '<!-- <img src="old.png"> -->' in html
    assert '<style data-inlined-from="a.css" title="Main" id="main-css">' in html
    assert 'alt="2 &gt; 1" src="data:image/png;base64,' in html  # the image after a quoted ">" was inlined
    assert "image-set(url(\"data:image/png;base64," in html
    assert bundler.find_unbundled_references(html) == []


def test_bundler_refuses_files_outside_the_site_and_reports_missing_ones(tmp_path: Path):
    (tmp_path / "secret.css").write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="outside the site"):
        bundler.build_standalone_html(_site(tmp_path, '<link rel="stylesheet" href="../secret.css">'), tmp_path / "o.html")
    with pytest.raises(FileNotFoundError):
        bundler.build_standalone_html(_site(tmp_path, '<script src="missing.js?v=2"></script>'), tmp_path / "o.html")


# --------------------------------------------------------------------------- B10: doctor tells the truth


def _mmx_info(version: str | None) -> dict:
    parsed = mmx.parse_mmx_version(version)
    return {
        "optional": True, "installed": version is not None, "cmd": "mmx", "version": version,
        "min_version": "1.0.31", "supported": None if version is None else (parsed is not None and parsed >= mmx.MIN_MMX_VERSION),
        "auth_ok": False, "latest_models": dict(mmx.LATEST_MODELS), "modalities": list(mmx.SUPPORTED_MODALITIES),
        "quota": {"general_pct": None, "video_pct": None, "interval_remains_ms": None},
    }


def _broken_site(tmp_path: Path) -> Path:
    site = tmp_path / "site"
    shutil.copytree(paths.SITE_DIR, site)
    return site


def test_doctor_reports_broken_inputs_and_strict_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    site = _broken_site(tmp_path)
    (site / "manifest.webmanifest").write_text("{ not json", encoding="utf-8")
    (site / "icons" / "icon-512.png").unlink()
    status = tmp_path / "project-status.json"
    status.write_text('{"stage": "99"}', encoding="utf-8")
    monkeypatch.setattr(cli, "SITE_DIR", site)
    monkeypatch.setattr(cli, "PROJECT_STATUS_PATH", status)
    monkeypatch.setattr(cli, "mmx_doctor", lambda: _mmx_info(None))

    assert cli.main(["doctor"]) == 0  # the page itself still loads
    out = json.loads(capsys.readouterr().out)
    assert out["site_ready"] is True and out["pwa_ready"] is False and out["project_status"] is None
    assert {k for k, v in out["checks"].items() if not v["ok"]} == {"manifest", "icons", "service_worker", "project_status"}
    assert cli.main(["doctor", "--strict"]) == 1
    capsys.readouterr()


def test_doctor_reads_icon_token_lists_and_real_manifest_links(tmp_path: Path):
    site = _broken_site(tmp_path)
    manifest = json.loads((site / "manifest.webmanifest").read_text(encoding="utf-8"))
    manifest["icons"] = [
        {"src": "icons/icon-512.png", "sizes": "192x192 512x512", "type": "image/png", "purpose": "any maskable"},
        {"src": "icons/icon-192.png", "sizes": ["192x192"], "purpose": {"x": 1}},  # malformed: ignored, no crash
    ]
    (site / "manifest.webmanifest").write_text(json.dumps(manifest), encoding="utf-8")
    index = (site / "index.html").read_text(encoding="utf-8")
    (site / "index.html").write_text(index.replace('rel="manifest"', "rel='manifest'"), encoding="utf-8")
    checks = cli.site_checks(site)
    assert checks["icons"]["ok"] is True and checks["manifest_link"]["ok"] is True

    commented = index.replace('<link rel="manifest" href="manifest.webmanifest">', '<!-- <link rel="manifest" href="manifest.webmanifest"> -->')
    assert commented != index
    (site / "index.html").write_text(commented, encoding="utf-8")
    assert cli.site_checks(site)["manifest_link"]["ok"] is False


def test_doctor_reports_unreadable_site_files_instead_of_crashing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    site = _broken_site(tmp_path)
    (site / "index.html").write_bytes(b"\xff\xfe<html>")
    (site / "sw.js").write_bytes(b"\xff\xfe const SHELL = [];")
    checks = cli.site_checks(site)
    assert checks["site_index"] == {"ok": False, "detail": "site/index.html unreadable (UnicodeDecodeError)"}
    assert checks["service_worker"]["ok"] is False and "unreadable" in checks["service_worker"]["detail"]
    monkeypatch.setattr(cli, "SITE_DIR", site)
    monkeypatch.setattr(cli, "mmx_doctor", lambda: _mmx_info(None))
    assert cli.main(["doctor", "--strict"]) == 1
    assert json.loads(capsys.readouterr().out)["site_ready"] is False


def test_doctor_strict_passes_on_the_real_site_without_mmx(monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.setattr(cli, "mmx_doctor", lambda: _mmx_info(None))
    assert cli.main(["doctor", "--strict"]) == 0  # MiniMax stays optional
    assert "mmx" not in json.loads(capsys.readouterr().out)["checks"]


@pytest.mark.parametrize("version,supported", [("mmx 1.0.20", False), ("mmx/1.0.31", True), ("mmx 2.1.0", True), ("mmx dev", False)])
def test_doctor_distinguishes_installed_from_supported_mmx(version, supported, monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.setattr(cli, "mmx_doctor", lambda: _mmx_info(version))
    assert cli.main(["doctor"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["mmx"]["supported"] is supported and out["checks"]["mmx"]["ok"] is supported
    assert cli.main(["doctor", "--require-mmx"]) == (0 if supported else 1)
    assert cli.main(["doctor", "--strict"]) == (0 if supported else 1)
    capsys.readouterr()


def test_mmx_doctor_parses_the_version_without_paid_calls():
    calls: list[list[str]] = []

    def runner(cmd):
        calls.append(list(cmd))
        if cmd[-1] == "--version":
            return mmx.InvokeResult(action="version", args=list(cmd), exit_code=0, stdout="mmx 1.0.20\n")
        return mmx.InvokeResult(action="auth", args=list(cmd), exit_code=1, stderr="no auth")

    info = mmx.mmx_doctor(runner=runner)
    assert info["installed"] is True and info["supported"] is False and info["min_version"] == "1.0.31"
    assert all(c[1:] in (["--version"], ["auth", "status", "--output", "json"]) for c in calls)


def test_offline_standalone_bundle_stays_within_size_budget(tmp_path: Path):
    status_file = paths.PROJECT_STATUS_PATH
    status = json.loads(status_file.read_text(encoding="utf-8")) if status_file.is_file() else {}
    budget_kb = int(status.get("offline_bundle_budget_kb") or 512)
    out = bundler.build_standalone_html(paths.SITE_DIR, tmp_path / "standalone.html")
    size_kb = out.stat().st_size / 1024.0
    assert 0 < size_kb <= budget_kb, f"Offline bundle is {size_kb:.1f} KiB, exceeds {budget_kb} KiB budget"
