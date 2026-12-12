"""Command-line interface for WebApp Starter.

Commands:
  - status  : Read or update project-status.json (00-05 lifecycle stage & focus)
  - doctor  : Verify Python, portable paths, site/ health, PWA files, and optional MiniMax mmx 1.0.31+
  - models  : Print pinned MiniMax M4 / H3 / Speech 2.8 HD / ASR 1.0 / VLM / Music 3.0 matrix
  - build   : Bundle site/ into a single autonomous offline HTML file in dist/
  - serve   : Start a local-first HTTP server strictly bound to 127.0.0.1
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import sys
from pathlib import Path

from . import APP_NAME, APP_SLUG, __version__
from .bundler import build_standalone_html, link_tags
from .mmx import LATEST_MODELS, mmx_doctor
from .paths import DIST_DIR, DOCS_DIR, LIFECYCLE_DIRS, PROJECT_STATUS_PATH, REPO_ROOT, SITE_DIR

VALID_STAGES = ("00", "01", "02", "03", "04", "05")


class _LocalStaticHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".html": "text/html; charset=utf-8",
        ".svg": "image/svg+xml",
        ".json": "application/json; charset=utf-8",
        ".webmanifest": "application/manifest+json; charset=utf-8",
    }

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


class ProjectStatusError(ValueError):
    """project-status.json exists but cannot be used (unreadable, malformed or schema-invalid)."""


STATUS_STRING_KEYS = ("name", "slug", "kind", "stage", "focus")
STATUS_REQUIRED_KEYS = ("name", "slug")  # every status file the boilerplate writes carries these


def read_project_status(status_path: Path = PROJECT_STATUS_PATH) -> dict | None:
    """Return the status object, ``None`` when the file is absent, or raise ProjectStatusError."""
    if not status_path.exists():
        return None
    try:
        data = json.loads(status_path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise ProjectStatusError(f"{status_path}: unreadable ({exc})") from exc
    except json.JSONDecodeError as exc:
        raise ProjectStatusError(f"{status_path}: malformed JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise ProjectStatusError(f"{status_path}: expected a JSON object, found {type(data).__name__}")
    missing = [key for key in STATUS_REQUIRED_KEYS if key not in data]
    if missing:
        raise ProjectStatusError(f"{status_path}: missing required key(s) {', '.join(map(repr, missing))}")
    for key in STATUS_STRING_KEYS:
        if key in data and not isinstance(data[key], str):
            raise ProjectStatusError(f"{status_path}: {key!r} must be a string")
    if "stage" in data and data["stage"] not in VALID_STAGES:
        raise ProjectStatusError(f"{status_path}: stage {data['stage']!r} is not one of {', '.join(VALID_STAGES)}")
    return data


def _load_project_status(status_path: Path = PROJECT_STATUS_PATH) -> dict | None:
    """Lenient read for diagnostics: ``None`` when the file is absent or invalid."""
    try:
        return read_project_status(status_path)
    except ProjectStatusError:
        return None


def _write_json_atomic(path: Path, data: dict) -> None:
    tmp = path.with_name(f".{path.name}.tmp")
    try:
        tmp.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)  # gone after a successful replace; removes the leftover otherwise


def cmd_status(args: argparse.Namespace) -> int:
    """Show or update project-status.json.

    An absent file is created (with defaults) only when ``--stage`` or ``--focus`` asks for an
    update. A file that exists but is unreadable, malformed or schema-invalid (not an object,
    ``name`` or ``slug`` missing, a known key that is not a string, an unknown stage) is never
    replaced: the command fails and the original bytes stay as they were. A failed write leaves
    no temp file behind and is reported as an error.
    """
    status_path = Path(args.file) if getattr(args, "file", None) else PROJECT_STATUS_PATH
    try:
        stored = read_project_status(status_path)
    except ProjectStatusError as exc:
        print(f"ERROR: {exc}. Fix the file by hand (it was not changed).", file=sys.stderr)
        return 1
    data = dict(stored) if stored is not None else {
        "name": APP_NAME,
        "slug": APP_SLUG,
        "kind": "project",
        "stage": "00",
        "focus": "",
    }
    changed = False
    if getattr(args, "stage", None) is not None:
        if args.stage not in VALID_STAGES:
            print(f"ERROR: Invalid stage {args.stage!r}. Expected one of {', '.join(VALID_STAGES)}.", file=sys.stderr)
            return 1
        data["stage"] = args.stage
        changed = True
    if getattr(args, "focus", None) is not None:
        data["focus"] = args.focus.strip()
        changed = True
    if changed:
        try:
            _write_json_atomic(status_path, data)
        except OSError as exc:
            print(f"ERROR: {status_path}: could not be written ({exc}); it was not changed.", file=sys.stderr)
            return 1

    stage = str(data.get("stage", "00"))
    stage_dir = LIFECYCLE_DIRS.get(stage)
    payload = {
        **data,
        "stage_dir": str(stage_dir) if stage_dir else None,
        "status_file": str(status_path),
        "status_file_exists": status_path.exists(),
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def _check(ok: bool, detail: str) -> dict[str, object]:
    return {"ok": bool(ok), "detail": detail}


def _read_site_text(path: Path) -> tuple[str | None, str | None]:
    """(text, None), or (None, why it cannot be used): a broken file is a failed check, not a crash."""
    try:
        return path.read_bytes().decode("utf-8"), None
    except FileNotFoundError:
        return None, "missing"
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"unreadable ({exc.__class__.__name__})"


def _tokens_of(value: object, default: str = "") -> list[str]:
    """A Web Manifest token list (``sizes``, ``purpose``): space-separated, case-insensitive."""
    return (value if isinstance(value, str) else default).lower().split()


def site_checks(site_dir: Path = SITE_DIR) -> dict[str, dict[str, object]]:
    """Static readiness of the site and its PWA layer, without a browser or network."""
    checks: dict[str, dict[str, object]] = {}
    index_html, index_problem = _read_site_text(site_dir / "index.html")
    if index_html is not None and not index_html.strip():
        index_problem = "empty"
    checks["site_index"] = _check(
        index_problem is None, f"site/index.html {index_problem}" if index_problem else "site/index.html present"
    )
    index_html = index_html or ""

    manifest_path = site_dir / "manifest.webmanifest"
    manifest: dict | None = None
    try:
        loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest = loaded if isinstance(loaded, dict) else None
        problem = None if manifest is not None else "not a JSON object"
    except FileNotFoundError:
        problem = "missing"
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        problem = f"unreadable or malformed ({exc.__class__.__name__})"
    if manifest is not None:
        missing_keys = [k for k in ("name", "short_name", "start_url", "display", "icons") if not manifest.get(k)]
        problem = f"missing keys: {', '.join(missing_keys)}" if missing_keys else None
    checks["manifest"] = _check(problem is None, f"manifest.webmanifest {problem}" if problem else "manifest.webmanifest valid")

    icons = manifest.get("icons") if manifest is not None and isinstance(manifest.get("icons"), list) else []
    sources = [icon.get("src") for icon in icons if isinstance(icon, dict)]
    missing_icons = [src for src in sources if not src or not (site_dir / str(src)).is_file()]
    sizes = {
        (size, purpose)
        for icon in icons if isinstance(icon, dict)
        for size in _tokens_of(icon.get("sizes"))
        for purpose in _tokens_of(icon.get("purpose"), "any")
    }
    has_required = {("192x192", "any"), ("512x512", "any")} <= sizes
    checks["icons"] = _check(
        bool(icons) and not missing_icons and has_required,
        f"missing icon files: {missing_icons}" if missing_icons
        else ("declared icons present" if has_required else "needs 192x192 and 512x512 icons"),
    )

    sw_text, sw_problem = _read_site_text(site_dir / "sw.js")
    shell_missing: list[str] = []
    if sw_text is not None:
        match = re.search(r"const SHELL = \[(.*?)\];", sw_text, re.DOTALL)
        shell = re.findall(r"'([^']+)'", match.group(1)) if match else []
        shell_missing = [rel for rel in shell if rel != "./" and not (site_dir / rel).is_file()]
        detail = (f"service worker precaches missing files: {shell_missing}" if shell_missing
                  else ("service worker shell complete" if shell else "sw.js has no SHELL list"))
        checks["service_worker"] = _check(bool(shell) and not shell_missing, detail)
    else:
        checks["service_worker"] = _check(False, f"site/sw.js {sw_problem}")
    linked = any(
        "manifest" in _tokens_of(link.get("rel")) and (link.get("href") or "").strip()
        for link in link_tags(index_html)
    )
    checks["manifest_link"] = _check(linked, "index.html links the manifest" if linked else "index.html does not link the manifest")
    return checks


def cmd_doctor(args: argparse.Namespace) -> int:
    checks = site_checks(SITE_DIR)
    try:
        status = read_project_status(PROJECT_STATUS_PATH)
        checks["project_status"] = _check(
            status is not None, "project-status.json valid" if status is not None else "project-status.json missing"
        )
    except ProjectStatusError as exc:
        status = None
        checks["project_status"] = _check(False, str(exc))
    mmx_info = mmx_doctor()
    if mmx_info.get("installed"):
        supported = mmx_info.get("supported") is not False
        checks["mmx"] = _check(
            supported,
            f"mmx {mmx_info.get('version')} " + ("supported" if supported else f"older than the supported {mmx_info.get('min_version')}"),
        )
    site_ok = checks["site_index"]["ok"]
    pwa_ok = all(checks[k]["ok"] for k in ("manifest", "icons", "service_worker", "manifest_link"))
    payload = {
        "app": APP_NAME,
        "slug": APP_SLUG,
        "version": __version__,
        "python": sys.version.split()[0],
        "paths": {
            "repo_root": str(REPO_ROOT),
            "site_dir": str(SITE_DIR),
            "docs_dir": str(DOCS_DIR),
            "dist_dir": str(DIST_DIR),
        },
        "project_status": status,
        "site_ready": site_ok,
        "pwa_ready": pwa_ok,
        "checks": checks,
        "mmx": mmx_info,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    failed = [name for name, check in checks.items() if not check["ok"]]
    if failed:
        print(f"doctor: failing checks: {', '.join(failed)}", file=sys.stderr)
    if not site_ok:
        return 1
    if getattr(args, "strict", False) and failed:
        return 1
    if getattr(args, "require_mmx", False) and not (mmx_info.get("installed") and mmx_info.get("supported")):
        return 1
    return 0


def cmd_models(_args: argparse.Namespace) -> int:
    print(json.dumps(LATEST_MODELS, indent=2, ensure_ascii=False))
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    site_dir = Path(args.site_dir) if args.site_dir else SITE_DIR
    out_path = Path(args.out) if args.out else (DIST_DIR / f"{APP_SLUG}-standalone.html")
    built = build_standalone_html(site_dir, out_path)
    size_kb = built.stat().st_size / 1024.0
    print(f"Built autonomous offline HTML: {built} ({size_kb:.1f} KB)")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    serve_dir = Path(args.dir).resolve() if args.dir else SITE_DIR.resolve()
    if not serve_dir.is_dir():
        print(f"ERROR: Directory not found: {serve_dir}", file=sys.stderr)
        return 1
    host = "127.0.0.1"
    port = int(args.port)
    handler = functools.partial(_LocalStaticHandler, directory=str(serve_dir))
    httpd = http.server.ThreadingHTTPServer((host, port), handler)
    actual_port = httpd.server_address[1]
    print(f"{APP_NAME} serving {serve_dir} at http://{host}:{actual_port}/ (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down local server.")
    finally:
        httpd.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_SLUG,
        description=f"{APP_NAME} — Cross-device web app & optional MiniMax mmx 1.0.31+ CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_st = sub.add_parser("status", help="Show or update project-status.json (00-05 lifecycle stage & focus)")
    p_st.add_argument("--stage", choices=VALID_STAGES, default=None, help="Set lifecycle stage (00..05)")
    p_st.add_argument("--focus", default=None, help="Update current focus summary")
    p_st.add_argument("--file", default=None, help="Override path to project-status.json")
    p_st.set_defaults(func=cmd_status)

    p_doc = sub.add_parser("doctor", help="Inspect Python, site/, paths, and optional MiniMax mmx status")
    p_doc.add_argument(
        "--require-mmx",
        action="store_true",
        help="Exit non-zero unless a supported MiniMax mmx CLI (1.0.31+) is installed",
    )
    p_doc.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when any check fails (status, manifest, icons, service worker shell, installed mmx version)",
    )
    p_doc.set_defaults(func=cmd_doctor)

    p_mod = sub.add_parser("models", help="Show pinned MiniMax M4 / H3 / 2.8-HD / ASR / VLM / Music 3.0 models")
    p_mod.set_defaults(func=cmd_models)

    p_bld = sub.add_parser("build", help="Bundle site/ into a single autonomous offline HTML file")
    p_bld.add_argument("--site-dir", default=None, help="Source site directory (default: site/)")
    p_bld.add_argument("--out", "-o", default=None, help="Output HTML path (default: dist/<slug>-standalone.html)")
    p_bld.set_defaults(func=cmd_build)

    p_srv = sub.add_parser("serve", help="Run a local-first static dev server bound strictly to 127.0.0.1")
    p_srv.add_argument("--port", "-p", type=int, default=8765, help="Local TCP port (default: 8765)")
    p_srv.add_argument("--dir", "-d", default=None, help="Directory to serve (default: site/)")
    p_srv.set_defaults(func=cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
