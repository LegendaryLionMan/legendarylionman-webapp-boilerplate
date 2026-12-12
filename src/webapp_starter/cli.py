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
import sys
from pathlib import Path

from . import APP_NAME, APP_SLUG, __version__
from .bundler import build_standalone_html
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


def _load_project_status(status_path: Path = PROJECT_STATUS_PATH) -> dict[str, str] | None:
    if not status_path.is_file():
        return None
    try:
        data = json.loads(status_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def cmd_status(args: argparse.Namespace) -> int:
    status_path = Path(args.file) if getattr(args, "file", None) else PROJECT_STATUS_PATH
    data = _load_project_status(status_path) or {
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
        status_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    stage = str(data.get("stage", "00"))
    stage_dir = LIFECYCLE_DIRS.get(stage)
    payload = {
        **data,
        "stage_dir": str(stage_dir) if stage_dir else None,
        "status_file": str(status_path),
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    site_ok = (SITE_DIR / "index.html").is_file()
    pwa_ok = (SITE_DIR / "manifest.webmanifest").is_file() and (SITE_DIR / "sw.js").is_file()
    mmx_info = mmx_doctor()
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
        "project_status": _load_project_status(),
        "site_ready": site_ok,
        "pwa_ready": pwa_ok,
        "mmx": mmx_info,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    if not site_ok:
        return 1
    if getattr(args, "require_mmx", False) and not mmx_info.get("installed"):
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
        help="Exit non-zero if optional MiniMax mmx CLI is not installed",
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
