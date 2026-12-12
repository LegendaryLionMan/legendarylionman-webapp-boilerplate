"""Autonomous single-file offline HTML bundler for WebApp Starter.

Inlines local CSS, JS and images from ``site/`` into one portable HTML file with
zero external CDN or font dependencies.

Blocks marked ``<!-- PWA-BEGIN -->`` … ``<!-- PWA-END -->`` (web app manifest,
icons, service worker registration) are removed: a single local file cannot be
installed as an app or register a service worker.

Supported subset (anything else fails a strict build instead of shipping a file
that silently fetches or breaks):

- ``<link rel="stylesheet" href="local.css">`` in any attribute order; ``media``
  is kept on the inlined ``<style>``. Relative ``url(...)`` references inside the
  CSS are resolved against the stylesheet and inlined as ``data:`` URIs.
- ``<script src="local.js">`` in any attribute order; ``type`` (``module``),
  ``nomodule``, ``id`` and ``data-*`` attributes are kept. ``defer``/``async``
  are only accepted on module scripts (inline module scripts are deferred too).
- ``<img src="local.png">``.
- A ``?query`` or ``#fragment`` on a local reference is ignored when the file is read.

Refused in strict mode: external or protocol-relative references, ``@import``,
``srcset``, ``<source>``/``poster`` media, residual ``<link>`` fetches
(preload, icon, manifest…), any ``url(...)`` left that is not a ``data:`` URI,
and a leftover service worker registration.
"""
from __future__ import annotations

import base64
import html as html_lib
import mimetypes
import re
from pathlib import Path

from . import APP_SLUG
from .paths import DIST_DIR, SITE_DIR

_LINK_RE = re.compile(r"<link\b(?P<attrs>[^>]*)>", re.IGNORECASE)
_SCRIPT_RE = re.compile(r"<script\b(?P<attrs>[^>]*)>(?P<body>.*?)</script\s*>", re.IGNORECASE | re.DOTALL)
_STYLE_RE = re.compile(r"(<style\b[^>]*>)(.*?)(</style\s*>)", re.IGNORECASE | re.DOTALL)
_IMG_RE = re.compile(r"<img\b(?P<attrs>[^>]*)>", re.IGNORECASE)
_TAG_RE = re.compile(r"<(?P<name>[a-zA-Z][a-zA-Z0-9-]*)\b(?P<attrs>[^>]*)>")
_ATTR_RE = re.compile(r"""([^\s"'=<>`/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
_CSS_URL_RE = re.compile(r"""url\(\s*(?P<q>["']?)(?P<ref>.*?)(?P=q)\s*\)""", re.IGNORECASE | re.DOTALL)
_CSS_IMPORT_RE = re.compile(r"@import\b", re.IGNORECASE)
_EXTERNAL_RESOURCE_RE = re.compile(
    r"""(?:src|href)\s*=\s*["']?\s*(?:https?:)?//[^"'\s>]+|@import\b|url\(\s*["']?\s*(?:https?:)?//""",
    re.IGNORECASE,
)
_PWA_BLOCK_RE = re.compile(r"[ \t]*<!-- PWA-BEGIN\b.*?<!-- PWA-END -->\n?", re.DOTALL)
_SAFE_SCHEMES = ("data:", "#", "mailto:", "tel:", "javascript:", "about:")
_URL_ATTRS = ("src", "href", "srcset", "poster", "data", "action", "formaction", "background", "imagesrcset")
_SCRIPT_KEEP_ATTRS = ("type", "nomodule", "id", "nonce", "crossorigin", "referrerpolicy")


class BundleError(ValueError):
    """The site uses something the single-file build cannot make offline."""


def _is_external(ref: str) -> bool:
    lower = ref.strip().lower()
    return lower.startswith(("http://", "https://", "//")) or bool(re.match(r"^[a-z][a-z0-9+.-]*://", lower))


def _is_safe(ref: str) -> bool:
    return ref.strip().lower().startswith(_SAFE_SCHEMES) or not ref.strip()


def _attrs(raw: str) -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for match in _ATTR_RE.finditer(raw):
        name = match.group(1).lower()
        value = next((g for g in match.group(2, 3, 4) if g is not None), None)
        found.setdefault(name, html_lib.unescape(value) if value is not None else None)
    return found


def _render_attrs(attrs: dict[str, str | None]) -> str:
    return "".join(
        f" {name}" if value is None else f' {name}="{html_lib.escape(value, quote=True)}"'
        for name, value in attrs.items()
    )


def _local_file(base_dir: Path, ref: str, site_dir: Path, kind: str) -> Path:
    path_part = re.split(r"[?#]", ref.strip(), maxsplit=1)[0]
    target = (base_dir / path_part).resolve()
    if site_dir not in (target, *target.parents):
        raise BundleError(f"{kind} outside the site folder: {ref}")
    if not target.is_file():
        raise FileNotFoundError(f"Referenced {kind} not found: {target}")
    return target


def _data_uri(asset_path: Path) -> str:
    mime, _ = mimetypes.guess_type(asset_path.name)
    mime = mime or "application/octet-stream"
    encoded = base64.b64encode(asset_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _inline_css_urls(css: str, base_dir: Path, site_dir: Path, *, strict: bool) -> str:
    if strict and _CSS_IMPORT_RE.search(css):
        raise BundleError("CSS @import is not supported in the offline bundle; merge the files instead.")

    def replace(match: re.Match[str]) -> str:
        ref = match.group("ref").strip()
        if _is_safe(ref):
            return match.group(0)
        if _is_external(ref):
            if strict:
                raise BundleError(f"Standalone offline bundle contains external dependencies: ['url({ref})']")
            return match.group(0)
        return f'url("{_data_uri(_local_file(base_dir, ref, site_dir, "CSS asset"))}")'

    return _CSS_URL_RE.sub(replace, css)


def find_external_dependencies(html: str) -> list[str]:
    """Return any external or protocol-relative stylesheet, script, image, url() or @import references."""
    return [m.group(0) for m in _EXTERNAL_RESOURCE_RE.finditer(html)]


def find_unbundled_references(html: str) -> list[str]:
    """Everything left in a built page that a browser would still fetch.

    ``<a href>`` navigation is allowed; script bodies are not scanned (they are code).
    """
    problems: list[str] = []
    markup = _SCRIPT_RE.sub(lambda m: f"<script{m.group('attrs')}></script>", html)
    styles = [m.group(2) for m in _STYLE_RE.finditer(markup)]
    markup = _STYLE_RE.sub(lambda m: m.group(1) + m.group(3), markup)
    for tag in _TAG_RE.finditer(markup):
        name = tag.group("name").lower()
        attrs = _attrs(tag.group("attrs"))
        if name == "a":
            continue
        if name == "link":
            rel = (attrs.get("rel") or "").lower()
            if rel.split() and set(rel.split()) <= {"canonical", "author", "license", "alternate", "help", "next", "prev", "search"}:
                continue
        for attr in _URL_ATTRS:
            value = attrs.get(attr)
            if value is None:
                continue
            if attr in ("srcset", "imagesrcset"):
                problems.append(f"<{name} {attr}> (srcset is not supported; use src)")
            elif not _is_safe(value):
                problems.append(f"<{name} {attr}={value!r}>")
        style_attr = attrs.get("style") or ""
        styles.append(style_attr)
    for css in styles:
        if _CSS_IMPORT_RE.search(css):
            problems.append("@import")
        problems += [f"url({m.group('ref').strip()})" for m in _CSS_URL_RE.finditer(css) if not _is_safe(m.group("ref"))]
    if "serviceWorker.register" in html:
        problems.append("service worker registration outside a PWA block")
    return problems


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

    if strict_offline:
        ext = find_external_dependencies(re.sub(r"<a\s+[^>]*>", "", html, flags=re.IGNORECASE))
        if ext:
            raise BundleError(f"Standalone offline bundle contains external dependencies: {ext}")

    def replace_link(match: re.Match[str]) -> str:
        attrs = _attrs(match.group("attrs"))
        if "stylesheet" not in (attrs.get("rel") or "").lower().split():
            return match.group(0)
        href = attrs.get("href") or ""
        if _is_external(href):
            return match.group(0)
        css_file = _local_file(src_dir, href, src_dir, "stylesheet")
        css_text = _inline_css_urls(css_file.read_text(encoding="utf-8"), css_file.parent, src_dir, strict=strict_offline)
        css_text = re.sub(r"</style", r"<\\/style", css_text, flags=re.IGNORECASE)
        media = attrs.get("media")
        media_attr = f' media="{html_lib.escape(media, quote=True)}"' if media and media.strip().lower() != "all" else ""
        return f'<style data-inlined-from="{html_lib.escape(href, quote=True)}"{media_attr}>\n{css_text}\n</style>'

    def replace_script(match: re.Match[str]) -> str:
        attrs = _attrs(match.group("attrs"))
        src = attrs.get("src")
        if src is None or _is_external(src):
            return match.group(0)
        is_module = (attrs.get("type") or "").strip().lower() == "module"
        if not is_module and ("defer" in attrs or "async" in attrs):
            raise BundleError(
                f"<script src={src!r} defer/async> cannot be inlined without changing when it runs; "
                "load it at the end of <body> or as type=\"module\"."
            )
        js_file = _local_file(src_dir, src, src_dir, "script")
        js_text = re.sub(r"</script", r"<\\/script", js_file.read_text(encoding="utf-8"), flags=re.IGNORECASE)
        kept = {k: v for k, v in attrs.items() if k in _SCRIPT_KEEP_ATTRS or k.startswith("data-")}
        return f'<script data-inlined-from="{html_lib.escape(src, quote=True)}"{_render_attrs(kept)}>\n{js_text}\n</script>'

    def replace_img(match: re.Match[str]) -> str:
        raw = match.group("attrs")
        attrs = _attrs(raw)
        src = attrs.get("src")
        if not src or _is_safe(src) or _is_external(src):
            return match.group(0)
        attrs["src"] = _data_uri(_local_file(src_dir, src, src_dir, "image"))
        closing = "/" if raw.rstrip().endswith("/") else ""
        return f"<img{_render_attrs({k: v for k, v in attrs.items() if k != '/'})}{closing}>"

    def replace_style(match: re.Match[str]) -> str:
        return match.group(1) + _inline_css_urls(match.group(2), src_dir, src_dir, strict=strict_offline) + match.group(3)

    html = _STYLE_RE.sub(replace_style, html)  # inline <style> blocks of index.html itself
    html = _LINK_RE.sub(replace_link, html)
    html = _SCRIPT_RE.sub(replace_script, html)
    html = _IMG_RE.sub(replace_img, html)

    if strict_offline:
        problems = find_unbundled_references(html)
        if problems:
            raise BundleError(f"Standalone offline bundle still references files or unsupported features: {problems}")

    out.write_text(html, encoding="utf-8")
    return out
