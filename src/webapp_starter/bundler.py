"""Autonomous single-file offline HTML bundler for WebApp Starter.

Inlines local CSS, JS, and optional image assets from ``site/`` into a single
portable HTML file with zero external CDN or font dependencies.

Blocks marked ``<!-- PWA-BEGIN -->`` … ``<!-- PWA-END -->`` (web app manifest,
icons, service worker registration) are removed: a single local file cannot be
installed as an app or register a service worker.
"""
from __future__ import annotations

import base64
import mimetypes
import re
from pathlib import Path

from . import APP_SLUG
from .paths import DIST_DIR, SITE_DIR

_CSS_LINK_RE = re.compile(
    r'<link\s+[^>]*rel=["\']stylesheet["\'][^>]*href=["\']([^"\']+)["\'][^>]*>',
    re.IGNORECASE,
)
_JS_SCRIPT_RE = re.compile(
    r'<script\s+[^>]*src=["\']([^"\']+)["\'][^>]*>\s*</script>',
    re.IGNORECASE,
)
_IMG_SRC_RE = re.compile(
    r'(<img\s+[^>]*src=["\'])([^"\']+)(["\'][^>]*>)',
    re.IGNORECASE,
)
_EXTERNAL_RESOURCE_RE = re.compile(
    r'(?:src|href)=["\']https?://[^"\']+["\']|@import\s+url\(["\']?https?://',
    re.IGNORECASE,
)
_PWA_BLOCK_RE = re.compile(r"[ \t]*<!-- PWA-BEGIN\b.*?<!-- PWA-END -->\n?", re.DOTALL)


def _is_external(ref: str) -> bool:
    lower = ref.strip().lower()
    return lower.startswith(("http://", "https://", "//", "data:", "mailto:", "tel:", "#"))


def _inline_image_as_data_uri(asset_path: Path) -> str:
    mime, _ = mimetypes.guess_type(asset_path.name)
    mime = mime or "application/octet-stream"
    encoded = base64.b64encode(asset_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def find_external_dependencies(html: str) -> list[str]:
    """Return any external HTTP(S) stylesheet, script, image, or @import references."""
    return [m.group(0) for m in _EXTERNAL_RESOURCE_RE.finditer(html)]


def build_standalone_html(
    site_dir: Path = SITE_DIR,
    output_path: Path | None = None,
    *,
    strict_offline: bool = True,
) -> Path:
    """Compile ``site/index.html`` + local CSS/JS/images into one offline HTML file."""
    src_dir = Path(site_dir).resolve()
    entry = src_dir / "index.html"
    if not entry.is_file():
        raise FileNotFoundError(f"Missing entry HTML: {entry}")

    out = Path(output_path) if output_path is not None else (DIST_DIR / f"{APP_SLUG}-standalone.html")
    out.parent.mkdir(parents=True, exist_ok=True)

    html = entry.read_text(encoding="utf-8")
    # Drop the installability blocks: manifest, icons and service worker registration.
    html = _PWA_BLOCK_RE.sub("", html)

    def _replace_css(match: re.Match[str]) -> str:
        href = match.group(1)
        if _is_external(href):
            return match.group(0)
        css_file = (src_dir / href).resolve()
        if not css_file.is_file():
            raise FileNotFoundError(f"Referenced stylesheet not found: {css_file}")
        css_text = css_file.read_text(encoding="utf-8")
        return f"<style data-inlined-from=\"{href}\">\n{css_text}\n</style>"

    def _replace_js(match: re.Match[str]) -> str:
        src = match.group(1)
        if _is_external(src):
            return match.group(0)
        js_file = (src_dir / src).resolve()
        if not js_file.is_file():
            raise FileNotFoundError(f"Referenced script not found: {js_file}")
        js_text = js_file.read_text(encoding="utf-8").replace("</script>", "<\\/script>")
        return f"<script data-inlined-from=\"{src}\">\n{js_text}\n</script>"

    def _replace_img(match: re.Match[str]) -> str:
        prefix, src, suffix = match.group(1), match.group(2), match.group(3)
        if _is_external(src):
            return match.group(0)
        img_file = (src_dir / src).resolve()
        if not img_file.is_file():
            raise FileNotFoundError(f"Referenced image not found: {img_file}")
        return f"{prefix}{_inline_image_as_data_uri(img_file)}{suffix}"

    html = _CSS_LINK_RE.sub(_replace_css, html)
    html = _JS_SCRIPT_RE.sub(_replace_js, html)
    html = _IMG_SRC_RE.sub(_replace_img, html)

    if strict_offline:
        # Ignore external links in plain <a href="https://..."> navigation anchors;
        # enforce zero external scripts, stylesheets, images, or CSS @imports.
        stripped = re.sub(r"<a\s+[^>]*>", "", html, flags=re.IGNORECASE)
        ext = find_external_dependencies(stripped)
        if ext:
            raise ValueError(f"Standalone offline bundle contains external dependencies: {ext}")

    out.write_text(html, encoding="utf-8")
    return out
