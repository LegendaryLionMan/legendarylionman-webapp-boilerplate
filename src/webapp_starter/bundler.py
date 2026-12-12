"""Autonomous single-file offline HTML bundler for WebApp Starter.

Inlines local CSS, JS and images from ``site/`` into one portable HTML file with
zero external CDN or font dependencies.

Blocks marked ``<!-- PWA-BEGIN -->`` … ``<!-- PWA-END -->`` (web app manifest,
icons, service worker registration) are removed: a single local file cannot be
installed as an app or register a service worker.

Supported subset (anything else fails a strict build instead of shipping a file
that silently fetches or breaks):

- ``<link rel="stylesheet" href="local.css">`` in any attribute order; ``media``,
  ``title``, ``id``, ``class`` and ``nonce`` are kept on the inlined ``<style>``.
  Relative ``url(...)`` references inside the CSS are resolved against the
  stylesheet and inlined as ``data:`` URIs.
- ``<script src="local.js">`` in any attribute order; ``type`` (``module``),
  ``nomodule``, ``id`` and ``data-*`` attributes are kept. ``defer``/``async``
  are only accepted on module scripts (inline module scripts are deferred too).
  Inlined scripts must be self-contained: their code is not rewritten.
- ``<img src="local.png">``.
- A ``?query`` or ``#fragment`` on a local reference is ignored when the file is read.

The page is read with a small tokenizer: attribute values may contain ``>``, and
comments plus the bodies of ``<script>``, ``<style>``, ``<textarea>`` and
``<title>`` are never treated as markup (an ``<img>`` inside a JavaScript string
is left alone).

Refused in strict mode: external or protocol-relative references, ``@import``,
``srcset``, ``image-set()`` with bare string references, ``<source>``/``poster``
media, residual ``<link>`` fetches (preload, icon, manifest…), alternate or
``disabled`` stylesheets, ``ping`` and ``xlink:href``, a ``<meta>`` refresh to
another page, ``import`` statements and ``import()`` calls left in inlined
scripts (they would resolve against the standalone file), any ``url(...)`` left
that is not a ``data:`` URI, and a leftover service worker registration.
Runtime requests made by script code (``fetch``, ``new Worker``) cannot be
detected; keep them out of offline builds.
"""
from __future__ import annotations

import base64
import html as html_lib
import mimetypes
import re
from pathlib import Path

from . import APP_SLUG
from .paths import DIST_DIR, SITE_DIR

_ATTRS = r"""(?:"[^"]*"|'[^']*'|[^'">])*"""  # attribute text: a quoted value may contain '>'
# One token at a time: a comment, a raw-text element with its body, or any other start tag.
_TOKEN_RE = re.compile(
    r"(?P<comment><!--.*?-->)"
    rf"|<(?P<raw>script|style|textarea|title)\b(?P<rattrs>{_ATTRS})>(?P<body>.*?)</(?P=raw)\s*>"
    rf"|<(?P<name>[a-zA-Z][a-zA-Z0-9:-]*)\b(?P<attrs>{_ATTRS})>",
    re.IGNORECASE | re.DOTALL,
)
_IMAGE_SET_RE = re.compile(r"image-set\(((?:[^()]|\([^()]*\))*)\)", re.IGNORECASE)
_STRING_RE = re.compile(r"""(["'])(.*?)\1""", re.DOTALL)
_STATIC_IMPORT_RE = re.compile(
    r"""(?:^|[;}\s])(?:import|export)\b[^;'"`]*?\bfrom\s*["']([^"']+)["']|(?:^|[;}\s])import\s*["']([^"']+)["']""",
    re.MULTILINE,
)
_DYNAMIC_IMPORT_RE = re.compile(r"""\bimport\s*\(\s*["'`]([^"'`]+)["'`]""")
_META_REFRESH_URL_RE = re.compile(r"""url\s*=\s*['"]?\s*([^'";]+)""", re.IGNORECASE)
_ATTR_RE = re.compile(r"""([^\s"'=<>`/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
_CSS_URL_RE = re.compile(r"""url\(\s*(?P<q>["']?)(?P<ref>.*?)(?P=q)\s*\)""", re.IGNORECASE | re.DOTALL)
_CSS_IMPORT_RE = re.compile(r"@import\b", re.IGNORECASE)
_EXTERNAL_RESOURCE_RE = re.compile(
    r"""(?:src|href)\s*=\s*["']?\s*(?:https?:)?//[^"'\s>]+|@import\b|url\(\s*["']?\s*(?:https?:)?//""",
    re.IGNORECASE,
)
_PWA_BLOCK_RE = re.compile(r"[ \t]*<!-- PWA-BEGIN\b.*?<!-- PWA-END -->\n?", re.DOTALL)
_SAFE_SCHEMES = ("data:", "#", "mailto:", "tel:", "javascript:", "about:")
_URL_ATTRS = (
    "src", "href", "srcset", "poster", "data", "action", "formaction", "background", "imagesrcset",
    "ping", "xlink:href",
)
_SCRIPT_KEEP_ATTRS = ("type", "nomodule", "id", "nonce", "crossorigin", "referrerpolicy")
_STYLE_KEEP_ATTRS = ("media", "title", "id", "class", "nonce")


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


def _bare_image_set_refs(css: str) -> list[str]:
    """String references inside ``image-set()`` that are not wrapped in ``url()``."""
    found: list[str] = []
    for match in _IMAGE_SET_RE.finditer(css):
        args = _CSS_URL_RE.sub("", match.group(1))
        found += [m.group(2) for m in _STRING_RE.finditer(args) if not _is_safe(m.group(2))]
    return found


def _tokens(html: str, handle) -> str:
    """Rebuild ``html`` token by token; ``handle(match)`` returns each token's replacement."""
    return _TOKEN_RE.sub(handle, html)


def _inline_css_urls(css: str, base_dir: Path, site_dir: Path, *, strict: bool) -> str:
    if strict and _CSS_IMPORT_RE.search(css):
        raise BundleError("CSS @import is not supported in the offline bundle; merge the files instead.")
    if strict and _bare_image_set_refs(css):
        raise BundleError(
            f"image-set() with bare string references is not supported: {_bare_image_set_refs(css)}; use url()."
        )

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


def link_tags(html: str) -> list[dict[str, str | None]]:
    """Attributes of every real ``<link>`` (not in comments, scripts or other raw text)."""
    found: list[dict[str, str | None]] = []

    def visit(match: re.Match[str]) -> str:
        if (match.group("name") or "").lower() == "link":
            found.append(_attrs(match.group("attrs")))
        return match.group(0)

    _tokens(html, visit)
    return found


def _import_specifiers(js: str, *, module: bool) -> list[str]:
    found = [m.group(1) for m in _DYNAMIC_IMPORT_RE.finditer(js)]
    if module:
        found += [m.group(1) or m.group(2) for m in _STATIC_IMPORT_RE.finditer(js)]
    return [spec for spec in found if not spec.strip().lower().startswith("data:")]


def find_unbundled_references(html: str) -> list[str]:
    """Everything left in a built page that a browser would still fetch.

    ``<a href>`` navigation is allowed (its ``ping`` and ``style`` are not). Comments and the
    bodies of ``<textarea>``/``<title>`` are text; script bodies are only checked for
    ``import`` statements and ``import()`` calls.
    """
    problems: list[str] = []
    styles: list[str] = []

    def check_tag(name: str, attrs: dict[str, str | None]) -> None:
        if name == "link":
            rel = (attrs.get("rel") or "").lower()
            if rel.split() and set(rel.split()) <= {"canonical", "author", "license", "alternate", "help", "next", "prev", "search"}:
                return
        if name == "meta" and (attrs.get("http-equiv") or "").strip().lower() == "refresh":
            target = _META_REFRESH_URL_RE.search(attrs.get("content") or "")
            if target and not _is_safe(target.group(1)):
                problems.append(f"<meta http-equiv=refresh url={target.group(1).strip()!r}>")
        for attr in _URL_ATTRS:
            value = attrs.get(attr)
            if value is None or (name == "a" and attr == "href"):
                continue
            if attr in ("srcset", "imagesrcset"):
                problems.append(f"<{name} {attr}> (srcset is not supported; use src)")
            elif not _is_safe(value):
                problems.append(f"<{name} {attr}={value!r}>")
        styles.append(attrs.get("style") or "")

    def visit(match: re.Match[str]) -> str:
        if match.group("comment"):
            return match.group(0)
        if match.group("raw"):
            raw, attrs, body = match.group("raw").lower(), _attrs(match.group("rattrs")), match.group("body")
            check_tag(raw, attrs)
            if raw == "style":
                styles.append(body)
            elif raw == "script":
                module = (attrs.get("type") or "").strip().lower() == "module"
                problems.extend(f"import {spec!r} in an inlined script" for spec in _import_specifiers(body, module=module))
            return match.group(0)
        check_tag(match.group("name").lower(), _attrs(match.group("attrs")))
        return match.group(0)

    _tokens(html, visit)
    for css in styles:
        if _CSS_IMPORT_RE.search(css):
            problems.append("@import")
        problems += [f"url({m.group('ref').strip()})" for m in _CSS_URL_RE.finditer(css) if not _is_safe(m.group("ref"))]
        problems += [f"image-set({ref!r})" for ref in _bare_image_set_refs(css)]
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

    def replace_link(whole: str, attrs: dict[str, str | None]) -> str:
        rel = (attrs.get("rel") or "").lower().split()
        if "stylesheet" not in rel:
            return whole
        href = attrs.get("href") or ""
        if _is_external(href):
            return whole
        if "alternate" in rel or "disabled" in attrs:
            if strict_offline:
                raise BundleError(
                    f"<link href={href!r}> is an alternate or disabled stylesheet; inlining would always apply it."
                )
            return whole
        css_file = _local_file(src_dir, href, src_dir, "stylesheet")
        css_text = _inline_css_urls(css_file.read_text(encoding="utf-8"), css_file.parent, src_dir, strict=strict_offline)
        css_text = re.sub(r"</style", r"<\\/style", css_text, flags=re.IGNORECASE)
        kept = {k: v for k, v in attrs.items() if k in _STYLE_KEEP_ATTRS and v is not None}
        if (kept.get("media") or "").strip().lower() == "all":
            kept.pop("media")
        return f'<style data-inlined-from="{html_lib.escape(href, quote=True)}"{_render_attrs(kept)}>\n{css_text}\n</style>'

    def replace_script(whole: str, attrs: dict[str, str | None]) -> str:
        src = attrs.get("src")
        if src is None or _is_external(src):
            return whole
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

    def replace_img(whole: str, raw: str, attrs: dict[str, str | None]) -> str:
        src = attrs.get("src")
        if not src or _is_safe(src) or _is_external(src):
            return whole
        attrs["src"] = _data_uri(_local_file(src_dir, src, src_dir, "image"))
        closing = "/" if raw.rstrip().endswith("/") else ""
        return f"<img{_render_attrs({k: v for k, v in attrs.items() if k != '/'})}{closing}>"

    def replace(match: re.Match[str]) -> str:
        whole = match.group(0)
        if match.group("comment"):
            return whole
        raw = (match.group("raw") or "").lower()
        if raw == "script":
            return replace_script(whole, _attrs(match.group("rattrs")))
        if raw == "style":  # a <style> block of index.html itself
            body_at = match.start("body") - match.start()
            body = _inline_css_urls(match.group("body"), src_dir, src_dir, strict=strict_offline)
            return whole[:body_at] + body + whole[body_at + len(match.group("body")):]
        if raw:  # textarea, title: text, never markup
            return whole
        name = match.group("name").lower()
        if name == "link":
            return replace_link(whole, _attrs(match.group("attrs")))
        if name == "img":
            return replace_img(whole, match.group("attrs"), _attrs(match.group("attrs")))
        return whole

    html = _tokens(html, replace)  # one pass: inlined code is never re-read as markup

    if strict_offline:
        problems = find_unbundled_references(html)
        if problems:
            raise BundleError(f"Standalone offline bundle still references files or unsupported features: {problems}")

    out.write_text(html, encoding="utf-8")
    return out
