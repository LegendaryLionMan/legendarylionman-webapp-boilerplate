"""Playwright multi-viewport E2E tests for Mobile, Tablet, Desktop 3-Pane & Offline Bundle."""
from __future__ import annotations

import functools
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

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


@pytest.fixture(scope="module")
def servers():
    bundle_path = build_standalone_html(SITE_DIR, DIST_DIR / "webapp-starter-standalone.html")

    site_httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(_QuietHandler, directory=str(SITE_DIR)))
    dist_httpd = socketserver.TCPServer(
        ("127.0.0.1", 0), functools.partial(_QuietHandler, directory=str(bundle_path.parent))
    )

    for srv in (site_httpd, dist_httpd):
        threading.Thread(target=srv.serve_forever, daemon=True).start()

    yield {
        "site_url": f"http://127.0.0.1:{site_httpd.server_address[1]}/index.html",
        "bundle_url": f"http://127.0.0.1:{dist_httpd.server_address[1]}/{bundle_path.name}",
    }

    site_httpd.shutdown()
    dist_httpd.shutdown()


@pytest.mark.browser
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

        page.goto(servers["site_url"], wait_until="load")
        page.wait_for_timeout(150)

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

        # 5. View navigation & modality selector
        if expect_dock:
            page.click('.mobile-dock [data-view="models"]')
        else:
            page.click('#top-tab-models')
        assert page.locator("#view-models").is_visible()

        if expect_dock:
            page.click('.mobile-dock [data-view="workspace"]')
        else:
            page.click('#top-tab-workspace')
        page.click('[data-modality="video"]')
        assert "MiniMax-H3" in page.locator("#sandbox-command").text_content()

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
