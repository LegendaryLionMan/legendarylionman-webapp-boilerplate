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


# --------------------------------------------------------------------------- B12–B16: accessibility

# Every visible text node against its composited background (WCAG 2.2 minimum, no rounding up).
LOW_CONTRAST_JS = r"""() => {
  function parse(c) {
    const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  }
  function over(top, bottom) {
    const a = top[3];
    return [0,1,2].map(i => top[i]*a + bottom[i]*(1-a)).concat([1]);
  }
  function lum(c) {
    const f = v => { v /= 255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); };
    return 0.2126*f(c[0]) + 0.7152*f(c[1]) + 0.0722*f(c[2]);
  }
  function bgOf(el) {
    const layers = []; let gradient = false;
    for (let n = el; n; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') gradient = true;
      const c = parse(cs.backgroundColor); if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
    }
    let base = [255,255,255,1];
    for (let i = layers.length - 1; i >= 0; i--) base = over(layers[i], base);
    return {bg: base, gradient};
  }
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode; if (!t.textContent.trim()) continue;
    const el = t.parentElement; if (!el || seen.has(el)) continue; seen.add(el);
    const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || el.closest('[hidden],[aria-hidden="true"]')) continue;
    if (el.closest('svg')) continue;
    let fg = parse(cs.color); const {bg, gradient} = bgOf(el);
    const op = parseFloat(cs.opacity); if (fg[3] < 1) fg = over(fg, bg);
    const L1 = lum(fg), L2 = lum(bg); const ratio = (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight) >= 700;
    const large = size >= 24 || (bold && size >= 18.66);
    const min = large ? 3 : 4.5;
    if (ratio < min) out.push({text: t.textContent.trim().slice(0,40), cls: el.className && String(el.className).slice(0,40), tag: el.tagName, color: cs.color, ratio: Math.round(ratio*100)/100, min, gradient});
  }
  return out;
}"""

ACTIONABLE_TARGETS_JS = """() => [...document.querySelectorAll('button, [role="tab"], input:not([type="checkbox"]), textarea, select, .primary-btn, .secondary-btn')]
  .filter((el) => el.getClientRects().length && !el.closest('[inert]') && getComputedStyle(el).visibility !== 'hidden')
  .map((el) => [el.id || el.className || el.tagName, el.getBoundingClientRect()])
  .filter(([, r]) => r.width < 43.5 || r.height < 43.5)
  .map(([name, r]) => name + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))"""


def _new_page(p, width: int, height: int = 900, reduced_motion: str = "no-preference"):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, reduced_motion=reduced_motion)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    return browser, page, errors


def _active(page) -> str:
    return page.evaluate("(() => { const a = document.activeElement; return a ? (a.id || a.className || a.tagName) : null; })()")


@pytest.mark.browser
@pytest.mark.parametrize("width", [390, 1280])
def test_help_dialog_isolates_the_keyboard_and_restores_focus(servers: dict[str, str], width: int):
    with sync_playwright() as p:
        browser, page, errors = _new_page(p, width)
        page.goto(servers["ai_url"], wait_until="load")
        theme = page.evaluate("document.documentElement.dataset.theme")
        # The help button is tablet-up; on phones the ? key opens help from whatever has focus.
        opener = "#shortcuts-btn" if width >= 768 else "#theme-toggle-btn"
        opener_id = opener[1:]

        def open_help():
            if width >= 768:
                page.click(opener)
            else:
                page.locator(opener).focus()
                page.keyboard.press("?")

        open_help()
        assert page.evaluate("document.getElementById('shortcuts-modal').open")
        assert _active(page) == "shortcuts-close-btn"
        # Shortcuts must not reach the page behind the dialog.
        for key in ("2", "t", "[", "3"):
            page.keyboard.press(key)
        assert page.evaluate("document.documentElement.dataset.theme") == theme
        assert page.locator("#view-workspace").is_visible()
        # Focus stays inside in both Tab directions.
        for key in ["Tab"] * 8 + ["Shift+Tab"] * 8:
            page.keyboard.press(key)
            assert page.evaluate("document.getElementById('shortcuts-modal').contains(document.activeElement)"), key
        page.keyboard.press("Escape")
        assert not page.evaluate("document.getElementById('shortcuts-modal').open")
        page.wait_for_function(f"document.activeElement && document.activeElement.id === '{opener_id}'", timeout=3000)

        # Keyboard reopening, then a tap outside the card closes it.
        page.keyboard.press("?")
        assert page.evaluate("document.getElementById('shortcuts-modal').open")
        page.mouse.click(3, 3)
        assert not page.evaluate("document.getElementById('shortcuts-modal').open")

        # The opener disappears while the dialog is open: focus falls back to the main area.
        open_help()
        page.evaluate(f"document.getElementById('{opener_id}').remove()")
        page.keyboard.press("Escape")
        page.wait_for_function("document.activeElement && document.activeElement.id === 'main-workspace'", timeout=3000)
        assert errors == [], errors
        browser.close()


@pytest.mark.browser
def test_inspector_drawer_is_inert_when_closed_and_reconciles_on_resize(servers: dict[str, str]):
    with sync_playwright() as p:
        browser, page, errors = _new_page(p, 390, 844)
        page.goto(servers["ai_url"], wait_until="load")
        inside = "document.getElementById('right-inspector').contains(document.activeElement)"

        # Closed: real Tab presses through the whole page never land in the off-screen drawer.
        page.locator("body").focus()
        for _ in range(60):
            page.keyboard.press("Tab")
            assert not page.evaluate(inside)

        # Open: focus moves in, the page behind is inert and does not scroll.
        page.click("#inspector-toggle-btn")
        assert _active(page) == "inspector-close-btn"
        assert page.evaluate("document.getElementById('main-workspace').inert && document.body.classList.contains('has-drawer-open')")
        for key in ["Tab"] * 10 + ["Shift+Tab"] * 10:
            page.keyboard.press(key)
            assert page.evaluate(inside), key
        # The help dialog opens above the drawer; Escape closes only the uppermost overlay.
        page.keyboard.press("?")
        page.keyboard.press("Escape")
        assert page.evaluate("document.getElementById('right-inspector').classList.contains('is-open')")
        page.keyboard.press("Escape")
        assert not page.evaluate("document.getElementById('right-inspector').classList.contains('is-open')")
        assert _active(page) == "inspector-toggle-btn"
        assert not page.evaluate("document.getElementById('main-workspace').inert")

        # A real pointer tap on the backdrop (hit-tested, not a synthetic click) closes it.
        page.click("#inspector-toggle-btn")
        box = page.locator("#right-inspector").bounding_box()
        assert box and box["x"] > 40, "the drawer leaves backdrop visible on its left"
        assert page.evaluate("document.elementFromPoint(20, 400).id") == "drawer-backdrop"
        page.mouse.click(20, 400)
        page.wait_for_timeout(100)
        assert not page.evaluate("document.getElementById('right-inspector').classList.contains('is-open')")
        assert _active(page) == "inspector-toggle-btn"

        # Open, then widen to the docked layout: nothing of the drawer is left over.
        page.click("#inspector-toggle-btn")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.wait_for_timeout(250)
        assert page.evaluate("""(() => ({
            backdrop: document.getElementById('drawer-backdrop').hidden,
            inert: [...document.querySelectorAll('[inert]')].length,
            lock: document.body.classList.contains('has-drawer-open'),
            expanded: document.getElementById('inspector-toggle-btn').getAttribute('aria-expanded'),
        }))()""") == {"backdrop": True, "inert": 0, "lock": False, "expanded": "false"}
        page.click("#top-tab-offline")  # desktop input is not intercepted
        assert page.locator("#view-offline").is_visible()
        page.locator("#insp-viewport").scroll_into_view_if_needed()
        assert page.locator("#insp-viewport").is_visible()

        # Narrow again with focus in the docked inspector: it becomes a closed, inert drawer.
        page.evaluate("document.getElementById('right-inspector').querySelector('dd').setAttribute('tabindex', '-1')")
        page.evaluate("document.getElementById('right-inspector').querySelector('dd').focus()")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(250)
        assert page.evaluate("document.getElementById('right-inspector').inert")
        assert not page.evaluate(inside)
        assert errors == [], errors
        browser.close()


@pytest.mark.browser
@pytest.mark.parametrize("mode,width,tablist", [
    ("ai", 1024, ".header-tabs"), ("plain", 1024, ".header-tabs"), ("ai", 390, ".mobile-dock"), ("plain", 390, ".mobile-dock"),
])
def test_tabs_move_focus_and_selection_with_arrow_keys(servers: dict[str, str], mode: str, width: int, tablist: str):
    order = ["workspace", "models", "offline"] if mode == "ai" else ["workspace", "offline"]
    with sync_playwright() as p:
        browser, page, errors = _new_page(p, width, 844)
        page.goto(servers[f"{mode}_url"], wait_until="load")
        tabs = f"{tablist} [role=tab]"
        # Only the selected tab is in the Tab order.
        assert page.evaluate(f"[...document.querySelectorAll('{tabs}')].filter(t => t.getClientRects().length && t.tabIndex === 0).length") == 1
        page.locator(f'{tablist} [data-view="workspace"]').focus()

        def state():
            return page.evaluate(f"""(() => {{
                const a = document.activeElement;
                const sel = [...document.querySelectorAll('{tabs}')].filter(t => t.getAttribute('aria-selected') === 'true');
                const panel = document.querySelector('.view-panel:not([hidden])');
                return [a.dataset.view, sel.map(t => t.dataset.view), panel.id, a.tabIndex];
            }})()""")

        for key, expected in [("ArrowRight", order[1]), ("End", order[-1]), ("ArrowRight", order[0]),
                              ("ArrowLeft", order[-1]), ("Home", order[0])]:
            page.keyboard.press(key)
            assert state() == [expected, [expected], f"view-{expected}", 0], (key, state())
        assert errors == [], errors
        browser.close()


@pytest.mark.browser
def test_prompt_preview_keeps_the_typed_text_out_of_the_command(servers: dict[str, str], tmp_path: Path):
    typed = "A \"blue\" café isn't plain\nline two — ✓ 100% ^&|"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        page = ctx.new_page()
        page.goto(servers["ai_url"], wait_until="load")
        page.fill("#sandbox-prompt", typed)
        for modality in ("text", "image", "video", "speech", "vision", "music"):
            page.click(f'[data-modality="{modality}"]')
            command = page.locator("#sandbox-command").text_content()
            assert "--prompt-file prompt.txt" in command and "café" not in command, command
        with page.expect_download() as info:
            page.click("#save-prompt-btn")
        saved = tmp_path / "prompt.txt"
        info.value.save_as(saved)
        assert info.value.suggested_filename == "prompt.txt"
        assert saved.read_bytes().decode("utf-8") == typed  # byte-exact UTF-8, no quoting
        page.click('[data-modality="asr"]')
        assert not page.locator("#save-prompt-btn").is_visible()
        ctx.close()
        browser.close()


@pytest.mark.browser
@pytest.mark.parametrize("width", [360, 390, 767, 768, 899, 900, 1023, 1024, 1199, 1200, 1280, 1440])
def test_every_width_keeps_targets_overflow_and_text_contrast(servers: dict[str, str], width: int):
    height = 800 if width < 1024 else 900
    with sync_playwright() as p:
        # Reduced motion: colours are measured after a theme switch, not mid-transition.
        browser, page, errors = _new_page(p, width, height, reduced_motion="reduce")
        page.goto(servers["ai_url"], wait_until="load")
        nav = ".mobile-dock" if width < 768 else ".header-tabs"
        problems: list[str] = []
        for theme in ("midnight-gold", "daylight-slate", "tokyo-night"):
            page.evaluate(f"document.documentElement.setAttribute('data-theme', '{theme}')")
            for view in ("workspace", "models", "offline"):
                page.click(f'{nav} [data-view="{view}"]')
                page.wait_for_timeout(60)
                overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                if overflow > 0:
                    problems.append(f"{theme}/{view}: overflow {overflow}px")
                problems += [f"{theme}/{view}: contrast {f['ratio']} < {f['min']} on {f['text']!r}" for f in page.evaluate(LOW_CONTRAST_JS)]
                problems += [f"{theme}/{view}: target {t}" for t in page.evaluate(ACTIONABLE_TARGETS_JS)]
            if width < 1200:  # the drawer and the dialog, open
                page.click("#inspector-toggle-btn")
                problems += [f"{theme}/drawer: contrast {f['ratio']} on {f['text']!r}" for f in page.evaluate(LOW_CONTRAST_JS)]
                page.keyboard.press("Escape")
            page.keyboard.press("?")
            problems += [f"{theme}/dialog: contrast {f['ratio']} on {f['text']!r}" for f in page.evaluate(LOW_CONTRAST_JS)]
            page.keyboard.press("Escape")
        page.emulate_media(media="print")
        chrome = page.evaluate("""[...document.querySelectorAll('.app-header, .left-rail, .right-inspector, .mobile-dock, .toast, .modal-dialog')]
            .filter((el) => getComputedStyle(el).display !== 'none').map((el) => el.className)""")
        assert chrome == [], f"printed app chrome: {chrome}"
        assert problems == [], problems
        assert errors == [], errors
        browser.close()


@pytest.mark.browser
@pytest.mark.parametrize("width,height", [(390, 844), (1280, 800)])
def test_wcag_aa_landmarks_labels_and_heading_hierarchy(servers: dict[str, str], width: int, height: int):
    """Verify WCAG 2.1 AA structural landmarks, accessible names, labels, and single H1 without external CDNs."""
    with sync_playwright() as p:
        browser, page, errors = _new_page(p, width, height)
        page.goto(servers["ai_url"], wait_until="load")
        report = page.evaluate("""() => {
            const issues = [];
            if (!document.documentElement.lang) issues.push("missing <html lang>");
            if (!document.querySelector("main")) issues.push("missing <main> landmark");
            const h1s = [...document.querySelectorAll("h1")].filter(el => el.getClientRects().length > 0);
            if (h1s.length !== 1) issues.push(`expected 1 visible <h1>, got ${h1s.length}`);

            let prevLevel = 0;
            for (const h of document.querySelectorAll("h1, h2, h3, h4, h5, h6")) {
                if (!h.getClientRects().length || h.closest("[hidden]")) continue;
                const lvl = Number(h.tagName.slice(1));
                if (prevLevel && lvl > prevLevel + 1) issues.push(`skipped heading level h${prevLevel}->h${lvl}`);
                prevLevel = lvl;
            }

            for (const btn of document.querySelectorAll("button, a[href], [role='tab']")) {
                if (!btn.getClientRects().length || btn.closest("[hidden],[inert]")) continue;
                const name = (btn.getAttribute("aria-label") || btn.getAttribute("aria-labelledby") || btn.textContent || "").trim();
                if (!name) issues.push(`unnamed control: ${btn.outerHTML.slice(0, 80)}`);
            }

            for (const img of document.querySelectorAll("img")) {
                if (!img.hasAttribute("alt")) issues.push(`img missing alt: ${img.src.slice(0, 60)}`);
            }

            for (const field of document.querySelectorAll("input, select, textarea")) {
                if (!field.getClientRects().length || field.type === "hidden" || field.closest("[hidden],[inert]")) continue;
                const id = field.id;
                const hasLabel = (id && document.querySelector(`label[for="${CSS.escape(id)}"]`))
                    || field.closest("label")
                    || field.getAttribute("aria-label")
                    || field.getAttribute("aria-labelledby");
                if (!hasLabel) issues.push(`unlabeled form control: ${field.tagName}#${id || "?"}`);
            }
            return issues;
        }""")
        assert report == [], f"WCAG 2.1 AA structural issues ({width}x{height}): {report}"
        assert errors == [], errors
        browser.close()
