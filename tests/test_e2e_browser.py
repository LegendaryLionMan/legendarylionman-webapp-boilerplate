"""Playwright multi-viewport E2E tests for Mobile, Tablet, Desktop 3-Pane & Offline Bundle."""
from __future__ import annotations

import functools
import re
import shutil
import socketserver
import threading
from pathlib import Path

import pytest

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright

from webapp_starter.bundler import build_standalone_html
from webapp_starter.cli import _LocalStaticHandler
from webapp_starter.paths import DIST_DIR, SITE_DIR


class _QuietHandler(_LocalStaticHandler):
    """The dev server of `cli serve` (correct .webmanifest MIME), without request logging."""

    timeout = 10  # an idle pre-connected browser socket cannot hold a worker forever

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


class _Server(socketserver.ThreadingTCPServer):
    """Threaded, like `cli serve`: Chromium opens idle speculative connections, which would
    block a single-threaded server (and its shutdown()) until they time out."""

    daemon_threads = True
    allow_reuse_address = True


def _site_variant(dest: Path, mmx_enabled: bool) -> Path:
    """A copy of site/ with the MiniMax switch set as `bootstrap --without-mmx` would set it."""
    shutil.copytree(SITE_DIR, dest)
    index = dest / "index.html"
    html = index.read_text(encoding="utf-8")
    flag = "true" if mmx_enabled else "false"
    index.write_text(re.sub(r'data-mmx-enabled="(?:true|false)"', f'data-mmx-enabled="{flag}"', html, count=1), encoding="utf-8")
    return dest


@pytest.fixture(scope="module")
def servers(tmp_path_factory: pytest.TempPathFactory):
    bundle_path = build_standalone_html(SITE_DIR, DIST_DIR / "webapp-starter-standalone.html")
    variants = tmp_path_factory.mktemp("site-variants")
    directories = {
        "site": SITE_DIR,
        "ai": _site_variant(variants / "ai", True),
        "plain": _site_variant(variants / "plain", False),
        "dist": bundle_path.parent,
    }
    httpds = {
        key: _Server(("127.0.0.1", 0), functools.partial(_QuietHandler, directory=str(path)))
        for key, path in directories.items()
    }
    for srv in httpds.values():
        threading.Thread(target=srv.serve_forever, daemon=True).start()

    def url(key: str, name: str = "index.html") -> str:
        return f"http://127.0.0.1:{httpds[key].server_address[1]}/{name}"

    yield {
        "site_url": url("site"),
        "ai_url": url("ai"),
        "plain_url": url("plain"),
        "bundle_url": url("dist", bundle_path.name),
    }

    for srv in httpds.values():
        srv.shutdown()


@pytest.mark.browser
@pytest.mark.parametrize("mode", ["ai", "plain"])
@pytest.mark.parametrize(
    "label,width,height,expect_dock,expect_rail,expect_docked_inspector",
    [
        ("mobile-360", 360, 800, True, False, False),
        ("mobile-390", 390, 844, True, False, False),
        ("tablet-portrait", 768, 1024, False, False, False),
        ("tablet-landscape", 1024, 768, False, True, False),
        ("desktop-1280", 1280, 800, False, True, True),
        ("desktop-1440", 1440, 900, False, True, True),
    ],
)
def test_cross_device_layout_and_interactions(
    servers: dict[str, str],
    mode: str,
    label: str,
    width: int,
    height: int,
    expect_dock: bool,
    expect_rail: bool,
    expect_docked_inspector: bool,
):
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": width, "height": height})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        page.goto(servers[f"{mode}_url"], wait_until="load")
        page.wait_for_timeout(150)
        label = f"{label}-{mode}"
        assert page.evaluate("document.documentElement.getAttribute('data-mmx-enabled')") == ("true" if mode == "ai" else "false")

        # 1. Zero horizontal overflow
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 0, f"{label}: horizontal overflow of {overflow}px"

        # 2. Breakpoint pane visibility
        dock_visible = page.locator(".mobile-dock").is_visible()
        rail_visible = page.locator("#left-rail").is_visible()
        insp_pos = page.evaluate("getComputedStyle(document.getElementById('right-inspector')).position")

        assert dock_visible is expect_dock, f"{label}: expected mobile dock={expect_dock}, got {dock_visible}"
        assert rail_visible is expect_rail, f"{label}: expected left rail={expect_rail}, got {rail_visible}"
        if expect_docked_inspector:
            assert insp_pos == "sticky", f"{label}: expected docked sticky inspector, got {insp_pos}"
        else:
            assert insp_pos == "fixed", f"{label}: expected slide-over drawer inspector, got {insp_pos}"

        # 3. Tap target minimum size (>= 44x44px) on visible primary controls
        undersized = page.evaluate(
            """() => {
                const bad = [];
                document.querySelectorAll('.icon-btn, .action-btn, .tab-btn, .dock-btn, .primary-btn, .secondary-btn')
                  .forEach((el) => {
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) return;
                    if (r.width < 43.5 || r.height < 43.5) bad.push(el.id || el.className);
                  });
                return bad;
            }"""
        )
        assert undersized == [], f"{label}: undersized tap targets: {undersized}"

        # 4. Theme cycling persists across reload and updates meta[name=theme-color]
        page.click("#theme-toggle-btn")
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "daylight-slate"
        assert page.evaluate('document.querySelector(\'meta[name="theme-color"]\').content') == "#f8fafc"
        page.reload(wait_until="load")
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "daylight-slate"

        # 5. View navigation (+ the modality selector when MiniMax is enabled)
        nav = ".mobile-dock" if expect_dock else ".header-tabs"
        if mode == "ai":
            page.click(f'{nav} [data-view="models"]')
            assert page.locator("#view-models").is_visible()
            page.click(f'{nav} [data-view="workspace"]')
            page.click('[data-modality="video"]')
            assert "MiniMax-H3" in page.locator("#sandbox-command").text_content()
        else:
            # Every AI-only element is gone from layout, so neither pointer nor keyboard reaches it.
            rendered = page.evaluate(
                "[...document.querySelectorAll('.mmx-feature')].filter(el => el.getClientRects().length > 0).length"
            )
            assert rendered == 0, f"{label}: {rendered} AI-only elements are still rendered"
            page.keyboard.press("2")  # the Models shortcut does nothing without MiniMax
            assert not page.locator("#view-models").is_visible()
            assert page.locator("#view-workspace").is_visible()
            reached = []
            page.locator("body").focus()
            for _ in range(40):  # real Tab presses through the whole page
                page.keyboard.press("Tab")
                hit = page.evaluate("(document.activeElement && document.activeElement.closest('.mmx-feature')) ? (document.activeElement.id || document.activeElement.className) : null")
                if hit:
                    reached.append(hit)
            assert reached == [], f"{label}: keyboard focus reached AI-only controls: {reached}"
        page.click(f'{nav} [data-view="offline"]')
        assert page.locator("#view-offline").is_visible()
        page.click(f'{nav} [data-view="workspace"]')
        assert page.locator("#view-workspace").is_visible()

        # 6. Desktop rail collapse + keyboard shortcuts modal
        if expect_rail:
            page.keyboard.press("[")
            assert page.evaluate("document.getElementById('studio-shell').classList.contains('is-rail-collapsed')")
            page.keyboard.press("[")
            assert not page.evaluate("document.getElementById('studio-shell').classList.contains('is-rail-collapsed')")
            page.keyboard.press("?")
            assert page.locator("#shortcuts-modal").is_visible()
            page.keyboard.press("Escape")
            assert not page.locator("#shortcuts-modal").is_visible()

        assert errors == [], f"{label}: console/page errors: {errors}"
        ctx.close()
        browser.close()


@pytest.mark.browser
def test_site_is_installable_and_works_offline(servers: dict[str, str]):
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        page.goto(servers["site_url"], wait_until="load")
        assert page.locator('link[rel="manifest"]').get_attribute("href") == "manifest.webmanifest"

        # Chromium parses the manifest without errors.
        cdp = ctx.new_cdp_session(page)
        manifest_info = cdp.send("Page.getAppManifest")
        assert manifest_info.get("errors") == [], f"manifest errors: {manifest_info.get('errors')}"

        # The service worker installs, activates and takes control of the page.
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=15000)
        state = page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).active.state")
        assert state == "activated"

        cached = page.evaluate(
            "async () => { const key = (await caches.keys())[0]; return (await (await caches.open(key)).keys()).length; }"
        )
        assert cached >= 9, f"expected the precached shell in the cache, got {cached} entries"

        # Chromium accepts the app as installable (manifest, icons, service worker, secure context).
        installability = cdp.send("Page.getInstallabilityErrors")
        assert installability.get("installabilityErrors") == [], f"installability errors: {installability}"

        # Without a connection the shell still loads from the service worker cache.
        ctx.set_offline(True)
        page.reload(wait_until="load")
        assert page.locator("#studio-shell").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
        assert errors == [], f"console/page errors: {errors}"

        ctx.close()
        browser.close()


@pytest.mark.browser
def test_standalone_offline_bundle_makes_zero_external_requests(servers: dict[str, str]):
    external_urls: list[str] = []
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda req: external_urls.append(req.url) if not req.url.startswith("http://127.0.0.1") and not req.url.startswith("data:") else None)

        page.goto(servers["bundle_url"], wait_until="load")
        page.wait_for_timeout(200)
        assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
        assert external_urls == [], f"Unexpected external requests in offline bundle: {external_urls}"
        assert errors == [], f"Errors in standalone bundle: {errors}"

        ctx.close()
        browser.close()


def _set_sw(path: Path, *, app: str | None = None, version: int | None = None, extra_shell: str | None = None) -> None:
    sw = path / "sw.js"
    text = sw.read_text(encoding="utf-8")
    if app:
        text = re.sub(r"const APP = '[^']+';", f"const APP = '{app}';", text, count=1)
    if version is not None:
        text = re.sub(r"const VERSION = \d+;", f"const VERSION = {version};", text, count=1)
    if extra_shell:
        text = text.replace("const SHELL = [\n", f"const SHELL = [\n  '{extra_shell}',\n", 1)
    sw.write_text(text, encoding="utf-8")


@pytest.mark.browser
def test_apps_sharing_one_origin_keep_each_others_offline_copy(tmp_path: Path):
    """B01: GitHub Pages serves every project site of a user from one origin."""
    root = tmp_path / "origin"
    root.mkdir()
    slug = re.search(r"const APP = '([^']+)';", (SITE_DIR / "sw.js").read_text(encoding="utf-8")).group(1)
    shutil.copytree(SITE_DIR, root / "app-a")
    shutil.copytree(SITE_DIR, root / "app-c")  # same slug as app-a, another path
    shutil.copytree(SITE_DIR, root / "app-b")
    _set_sw(root / "app-b", app="other-app")
    (root / "index.html").write_text("<!doctype html><title>origin</title>", encoding="utf-8")

    httpd = _Server(("127.0.0.1", 0), functools.partial(_QuietHandler, directory=str(root)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"

    def cache_name(app: str, path: str, version: int) -> str:
        return f"{app}:/{path}/:v{version}"

    keys_js = "async () => (await caches.keys()).sort()"
    entries_js = "async (name) => (await (await caches.open(name)).keys()).map((r) => new URL(r.url).pathname)"

    def install(page, path: str) -> None:
        page.goto(f"{base}/{path}/", wait_until="load")
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=15000)

    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            ctx.on("weberror", lambda e: errors.append(str(e.error)))

            # Caches that exist before: another site's, and this app's own pre-scoping one.
            page = ctx.new_page()
            page.goto(f"{base}/index.html")
            page.evaluate("async (legacy) => { await caches.open('unrelated-site-v1'); await caches.open(legacy); }", f"{slug}-v1")

            for path in ("app-a", "app-b", "app-c"):
                page = ctx.new_page()
                install(page, path)
                page.close()

            page = ctx.new_page()
            page.goto(f"{base}/index.html")
            assert page.evaluate(keys_js) == sorted([
                cache_name(slug, "app-a", 1), cache_name("other-app", "app-b", 1),
                cache_name(slug, "app-c", 1), "unrelated-site-v1",
            ])
            for app, path in ((slug, "app-a"), ("other-app", "app-b"), (slug, "app-c")):
                cached = page.evaluate(entries_js, cache_name(app, path, 1))
                assert len(cached) >= 9 and all(url.startswith(f"/{path}/") for url in cached), cached

            # A failed update (missing shell file) keeps the working version and its cache.
            _set_sw(root / "app-a", version=2, extra_shell="missing.css")
            page.goto(f"{base}/app-a/", wait_until="load")
            page.evaluate("async () => { try { await (await navigator.serviceWorker.getRegistration()).update(); } catch (e) {} }")
            page.wait_for_timeout(800)
            keys = page.evaluate(keys_js)
            assert cache_name(slug, "app-a", 1) in keys and cache_name(slug, "app-a", 2) not in keys, keys
            assert page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).active.scriptURL")

            # A successful update replaces only this app's own cache.
            _set_sw(root / "app-a", version=3)
            (root / "app-a" / "sw.js").write_text(
                (root / "app-a" / "sw.js").read_text(encoding="utf-8").replace("  'missing.css',\n", ""), encoding="utf-8"
            )
            page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).update()")
            expected = sorted([
                cache_name(slug, "app-a", 3), cache_name("other-app", "app-b", 1),
                cache_name(slug, "app-c", 1), "unrelated-site-v1",
            ])
            for _ in range(100):  # the new version activates and removes only app-a's older caches
                if page.evaluate(keys_js) == expected:
                    break
                page.wait_for_timeout(150)
            assert page.evaluate(keys_js) == sorted([
                cache_name(slug, "app-a", 3), cache_name("other-app", "app-b", 1),
                cache_name(slug, "app-c", 1), "unrelated-site-v1",
            ])
            page.close()

            # The server goes away: every app still opens from its own cache in a new tab.
            httpd.shutdown()
            httpd.server_close()
            for path in ("app-a", "app-b", "app-c"):
                page = ctx.new_page()
                page.goto(f"{base}/{path}/", wait_until="load")
                assert page.locator("#studio-shell").is_visible(), path
                page.close()

            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
    assert errors == [], errors


def _open_isolated(p, bundle: Path, tmp: Path):
    """Copy a bundle alone into an empty folder and open it with no network and no service workers."""
    alone = tmp / "alone"
    alone.mkdir()
    target = alone / bundle.name
    shutil.copyfile(bundle, target)
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block", offline=True)
    requests: list[str] = []
    errors: list[str] = []
    page = ctx.new_page()
    page.on("request", lambda req: requests.append(req.url) if not req.url.startswith(("data:", target.as_uri())) else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(target.as_uri(), wait_until="load")
    page.wait_for_timeout(200)
    return browser, page, requests, errors


@pytest.mark.browser
@pytest.mark.parametrize("mode", ["ai", "plain"])
def test_standalone_bundle_works_alone_offline(tmp_path: Path, mode: str):
    site = _site_variant(tmp_path / "site", mode == "ai")
    bundle = build_standalone_html(site, tmp_path / "dist" / "app-standalone.html")
    html = bundle.read_text(encoding="utf-8")
    assert "PWA-BEGIN" not in html and 'rel="manifest"' not in html
    with sync_playwright() as p:
        browser, page, requests, errors = _open_isolated(p, bundle, tmp_path)
        assert page.locator("#studio-shell").is_visible()
        # Real interaction: switching the theme works without any file around it.
        before = page.evaluate("document.documentElement.dataset.theme")
        page.locator("#theme-toggle-btn").click()
        assert page.evaluate("document.documentElement.dataset.theme") != before
        assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
        assert requests == [], requests
        assert errors == [], errors
        browser.close()


@pytest.mark.browser
def test_standalone_bundle_keeps_print_media_and_modules(tmp_path: Path):
    site = tmp_path / "site"
    (site / "img").mkdir(parents=True)
    (site / "img" / "dot.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4" fill="#0a0"/></svg>',
        encoding="utf-8",
    )
    (site / "print.css").write_text("body { color: rgb(255, 0, 0); }", encoding="utf-8")
    (site / "main.css").write_text("#dot { width: 4px; height: 4px; background: url('img/dot.svg'); }", encoding="utf-8")
    (site / "app.mjs").write_text("export const ok = 'yes';\ndocument.body.dataset.ok = ok;\n", encoding="utf-8")
    (site / "index.html").write_text(
        '<!doctype html><html><head><meta charset="utf-8">'
        '<link media="print" href="print.css" rel="stylesheet"><link href="main.css" rel="stylesheet">'
        '</head><body><div id="dot"></div><script src="app.mjs" type="module"></script></body></html>',
        encoding="utf-8",
    )
    bundle = build_standalone_html(site, tmp_path / "dist" / "fixture.html")
    with sync_playwright() as p:
        browser, page, requests, errors = _open_isolated(p, bundle, tmp_path)
        assert page.evaluate("getComputedStyle(document.body).color") != "rgb(255, 0, 0)"  # print CSS stays print-only
        page.emulate_media(media="print")
        assert page.evaluate("getComputedStyle(document.body).color") == "rgb(255, 0, 0)"
        assert page.evaluate("document.body.dataset.ok") == "yes"  # the module ran as a module
        assert page.evaluate("getComputedStyle(document.getElementById('dot')).backgroundImage").startswith('url("data:image/svg+xml')
        assert requests == [] and errors == [], (requests, errors)
        browser.close()
