"""tools/qa_capture.py — Deterministic multi-viewport Playwright QA capture.

Captures Mobile (390x844 dark & light), Tablet Portrait (768x1024),
Tablet Landscape (1024x768), Desktop 3-Pane (1440x900), and the Autonomous
Offline HTML Bundle (1280x800), asserting:
  - 0 console errors & 0 uncaught page errors
  - 0px horizontal overflow
  - >= 44x44px tap targets on visible primary buttons

Apps bootstrapped ``--without-mmx`` (``data-mmx-enabled="false"``) have no MiniMax views:
shot 5 keeps the workspace as it is and shot 6 shows the Offline view instead of Models.
Screenshots wait for transient toasts (theme notices) to clear.
"""
from __future__ import annotations

import functools
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from webapp_starter.bundler import build_standalone_html  # noqa: E402
from webapp_starter.cli import _LocalStaticHandler  # noqa: E402
from webapp_starter.paths import DIST_DIR, QA_SCREENSHOTS_DIR, SITE_DIR  # noqa: E402


class _QuietHandler(_LocalStaticHandler):
    """The dev server of `cli serve` (manifest served as application/manifest+json), without request logging."""

    timeout = 10

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


class _Server(socketserver.ThreadingTCPServer):
    """Threaded: an idle speculative browser connection must not block the server or its shutdown()."""

    daemon_threads = True
    allow_reuse_address = True


def _start_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = _Server(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _assert_layout_hygiene(page: Page, label: str) -> None:
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert overflow <= 0, f"{label}: horizontal overflow of {overflow}px"

    undersized = page.evaluate(
        """() => {
            const bad = [];
            const sels = '.icon-btn, .action-btn, .tab-btn, .dock-btn, .primary-btn, .secondary-btn';
            document.querySelectorAll(sels).forEach((el) => {
                const r = el.getBoundingClientRect();
                if (r.width === 0 || r.height === 0) return;
                if (r.width < 43.5 || r.height < 43.5) {
                    bad.push(`${el.id || el.className}:${Math.round(r.width)}x${Math.round(r.height)}`);
                }
            });
            return bad;
        }"""
    )
    assert not undersized, f"{label}: undersized tap targets (<44px): {undersized}"


def _mmx_enabled(page: Page) -> bool:
    return page.evaluate("document.documentElement.getAttribute('data-mmx-enabled') !== 'false'")


def _settle(page: Page) -> None:
    """Wait until no toast covers the page, then for layout to settle."""
    page.wait_for_selector("#toast", state="hidden", timeout=10000)
    page.wait_for_timeout(150)


def capture_all() -> int:
    QA_SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    bundle_path = build_standalone_html(SITE_DIR, DIST_DIR / "webapp-starter-standalone.html")

    site_httpd, site_port = _start_server(SITE_DIR)
    dist_httpd, dist_port = _start_server(bundle_path.parent)
    site_url = f"http://127.0.0.1:{site_port}/index.html"
    bundle_url = f"http://127.0.0.1:{dist_port}/{bundle_path.name}"

    errors: list[str] = []

    def _wire_errors(page: Page, tag: str) -> None:
        page.on("pageerror", lambda e: errors.append(f"{tag} pageerror: {e}"))
        page.on(
            "console",
            lambda m: errors.append(f"{tag} console.{m.type}: {m.text}") if m.type == "error" else None,
        )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            # 1. Mobile (390x844 @ 2x) — Midnight Gold Dark Workspace
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = ctx.new_page()
            _wire_errors(page, "mobile-dark")
            page.goto(site_url, wait_until="load")
            page.wait_for_timeout(250)
            _assert_layout_hygiene(page, "mobile-dark")
            page.screenshot(path=str(QA_SCREENSHOTS_DIR / "01_mobile_dark.png"))

            # 2. Mobile (390x844 @ 2x) — Daylight Slate Light Theme
            page.click("#theme-toggle-btn")
            assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "daylight-slate"
            _settle(page)
            _assert_layout_hygiene(page, "mobile-light")
            page.screenshot(path=str(QA_SCREENSHOTS_DIR / "02_mobile_light.png"))
            ctx.close()

            # 3. Tablet Portrait (768x1024 @ 2x) — Workspace
            ctx = browser.new_context(viewport={"width": 768, "height": 1024}, device_scale_factor=2)
            page = ctx.new_page()
            _wire_errors(page, "tablet-portrait")
            page.goto(site_url, wait_until="load")
            page.wait_for_timeout(250)
            _assert_layout_hygiene(page, "tablet-portrait")
            page.screenshot(path=str(QA_SCREENSHOTS_DIR / "03_tablet_portrait.png"))
            ctx.close()

            # 4. Tablet Landscape (1024x768 @ 2x) — Left Rail + Split Workspace (Tokyo Night)
            ctx = browser.new_context(viewport={"width": 1024, "height": 768}, device_scale_factor=2)
            page = ctx.new_page()
            _wire_errors(page, "tablet-landscape")
            page.goto(site_url, wait_until="load")
            page.click('[data-set-theme="tokyo-night"]')
            _settle(page)
            _assert_layout_hygiene(page, "tablet-landscape")
            page.screenshot(path=str(QA_SCREENSHOTS_DIR / "04_tablet_landscape.png"))
            ctx.close()

            # 5. Desktop 3-Pane Studio (1440x900 @ 1x) — Rail + Canvas + Live Inspector
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            _wire_errors(page, "desktop-3pane")
            page.goto(site_url, wait_until="load")
            if _mmx_enabled(page):
                page.click('[data-modality="image"]')
            _settle(page)
            _assert_layout_hygiene(page, "desktop-3pane")
            page.screenshot(path=str(QA_SCREENSHOTS_DIR / "05_desktop_3pane.png"))
            ctx.close()

            # 6. Desktop Autonomous Single-File Offline Bundle (1280x800 @ 1x) — Models & Offline QA
            ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
            page = ctx.new_page()
            _wire_errors(page, "desktop-offline")
            page.goto(bundle_url, wait_until="load")
            page.click("#top-tab-models" if _mmx_enabled(page) else "#top-tab-offline")
            _settle(page)
            _assert_layout_hygiene(page, "desktop-offline")
            page.screenshot(path=str(QA_SCREENSHOTS_DIR / "06_desktop_models_offline.png"))
            ctx.close()

            browser.close()
    finally:
        site_httpd.shutdown()
        dist_httpd.shutdown()

    if errors:
        print("QA CAPTURE ERRORS:", errors, file=sys.stderr)
        return 1
    print(f"QA CAPTURE PASSED: 6 screenshots saved to {QA_SCREENSHOTS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(capture_all())
