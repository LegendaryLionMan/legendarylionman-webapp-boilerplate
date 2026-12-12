"""tools/render_icons.py — Generate the PWA icons of site/ (installable web app).

Renders the brand mark of `site/index.html` (rounded square, "A" glyph, gold dot)
on the midnight-gold background as crisp vector PNGs:

    site/icons/icon-192.png           192x192, rounded, transparent corners (purpose: any)
    site/icons/icon-512.png           512x512, rounded, transparent corners (purpose: any)
    site/icons/icon-maskable-512.png  512x512, full bleed, mark inside the safe zone (purpose: maskable)
    site/icons/apple-touch-icon.png   180x180, full bleed (iOS applies its own mask)

Usage:
    python tools/render_icons.py [--out site/icons] [--accent "#f0c53c"]

Re-run after changing the brand mark in `site/index.html` or the accent color, then
bump `VERSION` in `site/sw.js` so that installed copies fetch the new icons.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT / "site" / "icons"

# The brand mark of site/index.html, drawn in its original 28x28 box (header .brand-mark).
MARK = """
    <rect x="2" y="2" width="24" height="24" rx="7" fill="#f8fafc" fill-opacity="0.14" stroke="#f8fafc" stroke-width="1.8"/>
    <path d="M8 19L11.8 9h2.4L18 19h-2.5l-.8-2.4h-3.4L10.5 19H8zm4-4.4h2.1L13 11.4l-1 3.2z" fill="#f8fafc"/>
    <circle cx="20.2" cy="8.2" r="2.2" fill="{accent}"/>
"""

# (file name, pixel size, maskable?, transparent corners?)
ICONS = [
    ("icon-192.png", 192, False, True),
    ("icon-512.png", 512, False, True),
    ("icon-maskable-512.png", 512, True, False),
    ("apple-touch-icon.png", 180, True, False),
]


def build_icon_svg(size: int, *, maskable: bool, accent: str) -> str:
    """Return one icon as SVG: a 512-unit box scaled to `size` pixels."""
    # "any" icons carry the mark at 320 units; maskable icons keep it inside the
    # central 80 % safe zone (280 units, corners 198 units from the center).
    mark = 280 if maskable else 320
    scale = mark / 28.0
    offset = (512 - mark) / 2.0
    corner = 0 if maskable else 112
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#080d1a"/>
      <stop offset="0.56" stop-color="#0e1730"/>
      <stop offset="1" stop-color="#131634"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.8" cy="0.2" r="0.7">
      <stop offset="0" stop-color="{accent}" stop-opacity="0.30"/>
      <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="512" height="512" rx="{corner}" fill="url(#bg)"/>
  <rect width="512" height="512" rx="{corner}" fill="url(#glow)"/>
  <g transform="translate({offset:.2f} {offset:.2f}) scale({scale:.4f})">{MARK.format(accent=accent)}  </g>
</svg>"""


def render_icons(out_dir: Path = DEFAULT_OUT_DIR, accent: str = "#f0c53c") -> list[Path]:
    # Resolve first: --out may be relative to the working directory or outside the repo.
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, size, maskable, transparent in ICONS:
            page = browser.new_page(viewport={"width": size, "height": size})
            page.set_content(
                "<!doctype html><html><body style=\"margin:0;background:transparent\">"
                + build_icon_svg(size, maskable=maskable, accent=accent)
                + "</body></html>",
                wait_until="load",
            )
            out_path = out_dir / name
            # omit_background keeps the alpha channel outside the rounded corners.
            page.screenshot(path=str(out_path), omit_background=transparent)
            page.close()
            written.append(out_path)
        browser.close()
    return written


def _display_path(path: Path) -> str:
    """Repository-relative path when the file is inside the repo, otherwise the plain path."""
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the PWA icons of site/ (manifest.webmanifest).")
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="Output directory (default: site/icons)")
    parser.add_argument("--accent", default="#f0c53c", help="Accent color of the brand mark dot (default: #f0c53c)")
    args = parser.parse_args()

    for path in render_icons(Path(args.out), args.accent):
        print(f"icon: {_display_path(path)} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
