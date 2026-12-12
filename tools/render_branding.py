"""tools/render_branding.py — Generate signature 1120x360 @ 2x 04. Documentation/header-banner.png.

Renders a crisp, deterministic dark-midnight & glowing-gold hero banner matching
the Casio / Sonic Sounds / Pocket Fables visual identity, configurable via
``tools/branding.json`` and CLI flags.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = ROOT / "tools" / "branding.json"
DEFAULT_OUT_PATH = ROOT / "04. Documentation" / "header-banner.png"


def load_branding_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    if config_path.is_file():
        return json.loads(config_path.read_text(encoding="utf-8"))
    return {
        "eyebrow": "MOBILE · TABLET · DESKTOP 3-PANE · HARNESS-AGNOSTIC",
        "title_white": "WEBAPP",
        "title_gold": "BOILERPLATE",
        "subtitle": "Production-Grade Web App & Optional Multimodal AI Studio Template",
        "description": "Zero-build responsive HTML/CSS/JS, portable Python core, optional MiniMax mmx 1.0.31+, and autonomous offline HTML.",
        "pills": [
            {"label": "Mobile · Tablet · Desktop", "tone": "sky"},
            {"label": "Optional MiniMax M4 + H3", "tone": "pink"},
            {"label": "Autonomous Offline HTML", "tone": "mint"},
            {"label": "v1.0.0 · MIT", "tone": "gold"},
        ],
        "version": "1.0.0",
        "device_badge": "3-PANE STUDIO · 127.0.0.1",
        "status_right": "0 CDNS · 0 OVERFLOW",
    }


def build_banner_html(cfg: dict[str, Any]) -> str:
    eyebrow = html.escape(str(cfg.get("eyebrow", "")))
    title_white = html.escape(str(cfg.get("title_white", "WEBAPP")))
    title_gold = html.escape(str(cfg.get("title_gold", "BOILERPLATE")))
    subtitle = html.escape(str(cfg.get("subtitle", "")))
    desc = html.escape(str(cfg.get("description", "")))
    device_badge = html.escape(str(cfg.get("device_badge", "3-PANE STUDIO · 127.0.0.1")))
    status_right = html.escape(str(cfg.get("status_right", "0 CDNS · 0 OVERFLOW")))

    pills = cfg.get("pills") or []
    pill_html = "\n".join(
        f'<span class="pill {html.escape(str(p.get("tone", "sky")))}">{html.escape(str(p.get("label", "")))}</span>'
        for p in pills[:4]
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1120px;
    height: 360px;
    overflow: hidden;
    /* Transparent page: only the rounded .banner card is painted, so the PNG
       stays see-through outside its corners on GitHub light & dark themes. */
    background: transparent;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #f8fafc;
  }}
  .banner {{
    position: relative;
    width: 1120px;
    height: 360px;
    border-radius: 18px;
    overflow: hidden;
    background:
      radial-gradient(circle at 80% 45%, rgba(240, 197, 60, 0.16) 0%, rgba(56, 189, 248, 0.12) 38%, transparent 66%),
      radial-gradient(circle at 12% 88%, rgba(167, 139, 250, 0.14) 0%, transparent 52%),
      linear-gradient(135deg, #080d1a 0%, #0e1730 56%, #131634 100%);
    border: 1.5px solid rgba(148, 163, 184, 0.24);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 48px;
  }}
  .grid-overlay {{
    position: absolute;
    inset: 0;
    pointer-events: none;
    background-image:
      linear-gradient(rgba(148, 163, 184, 0.05) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.05) 1px, transparent 1px);
    background-size: 32px 32px;
  }}
  .left {{
    position: relative;
    z-index: 2;
    max-width: 615px;
  }}
  .eyebrow {{
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2.1px;
    text-transform: uppercase;
    color: #7dd3fc;
    margin-bottom: 10px;
  }}
  .title {{
    font-size: 56px;
    font-weight: 900;
    line-height: 1.02;
    letter-spacing: -1.1px;
    margin-bottom: 12px;
    white-space: nowrap;
  }}
  .title .white {{ color: #ffffff; }}
  .title .gold {{
    color: #f0c53c;
    font-style: italic;
    text-shadow: 0 0 28px rgba(240, 197, 60, 0.34);
  }}
  .subtitle {{
    font-size: 19px;
    font-weight: 700;
    color: #f1f5f9;
    margin-bottom: 10px;
  }}
  .desc {{
    font-size: 14px;
    line-height: 1.52;
    color: #94a3b8;
    margin-bottom: 22px;
    max-width: 575px;
  }}
  .pills {{
    display: flex;
    flex-wrap: nowrap;
    gap: 8px;
  }}
  .pill {{
    padding: 6px 11px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.15px;
    border: 1.4px solid;
    white-space: nowrap;
  }}
  .pill.sky  {{ color: #7dd3fc; border-color: rgba(56, 189, 248, 0.55); background: rgba(14, 116, 144, 0.22); }}
  .pill.pink {{ color: #f9a8d4; border-color: rgba(244, 114, 182, 0.55); background: rgba(157, 23, 77, 0.22); }}
  .pill.mint {{ color: #86efac; border-color: rgba(74, 222, 128, 0.55); background: rgba(20, 83, 45, 0.24); }}
  .pill.gold {{ color: #fde047; border-color: rgba(250, 204, 21, 0.62); background: rgba(113, 63, 18, 0.28); }}

  /* Right visual: 3-pane desktop studio + overlapping mobile phone preview */
  .right {{
    position: relative;
    z-index: 2;
    width: 392px;
    height: 294px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .desktop-frame {{
    width: 356px;
    height: 248px;
    border-radius: 16px;
    background: linear-gradient(160deg, #16203a 0%, #0b1122 100%);
    border: 1.8px solid rgba(125, 211, 252, 0.45);
    box-shadow: 0 22px 48px rgba(0, 0, 0, 0.58), 0 0 34px rgba(56, 189, 248, 0.16);
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    transform: translate(-12px, -10px);
  }}
  .frame-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: Consolas, monospace;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.8px;
    color: #94a3b8;
  }}
  .frame-top .dot-group {{
    display: flex;
    align-items: center;
    gap: 6px;
    color: #f0c53c;
  }}
  .dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #38bdf8;
    display: inline-block;
  }}
  .panes {{
    flex: 1;
    display: grid;
    grid-template-columns: 62px 1fr 78px;
    gap: 8px;
  }}
  .pane {{
    border-radius: 10px;
    background: rgba(7, 11, 22, 0.86);
    border: 1px solid rgba(148, 163, 184, 0.2);
    padding: 8px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}
  .rail-bar {{
    height: 10px;
    border-radius: 4px;
    background: rgba(148, 163, 184, 0.18);
  }}
  .rail-bar.active {{
    background: linear-gradient(90deg, #f0c53c, #fbbf24);
  }}
  .canvas-hero {{
    height: 44px;
    border-radius: 7px;
    background: linear-gradient(135deg, rgba(240, 197, 60, 0.22), rgba(56, 189, 248, 0.18));
    border: 1px solid rgba(240, 197, 60, 0.45);
    padding: 7px 9px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 4px;
  }}
  .line-bright {{ height: 6px; width: 72%; border-radius: 3px; background: #f8fafc; }}
  .line-muted  {{ height: 5px; width: 54%; border-radius: 3px; background: rgba(148, 163, 184, 0.48); }}
  .canvas-cards {{
    flex: 1;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }}
  .mini-card {{
    border-radius: 7px;
    background: rgba(17, 26, 49, 0.95);
    border: 1px solid rgba(148, 163, 184, 0.18);
    padding: 7px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .mini-chip {{
    height: 12px;
    width: 44px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.25);
    border: 1px solid rgba(56, 189, 248, 0.55);
  }}
  .mini-chip.gold {{
    background: rgba(240, 197, 60, 0.25);
    border-color: rgba(240, 197, 60, 0.65);
  }}
  .insp-row {{
    height: 14px;
    border-radius: 4px;
    background: rgba(148, 163, 184, 0.14);
    border: 1px solid rgba(148, 163, 184, 0.16);
  }}
  .insp-row.mint {{
    border-color: rgba(74, 222, 128, 0.48);
    background: rgba(74, 222, 128, 0.16);
  }}
  .frame-foot {{
    display: flex;
    justify-content: space-between;
    padding-right: 100px;
    font-family: Consolas, monospace;
    font-size: 9.5px;
    color: #7dd3fc;
  }}

  /* Overlapping crisp mobile preview */
  .phone {{
    position: absolute;
    right: -4px;
    bottom: 6px;
    width: 102px;
    height: 176px;
    border-radius: 18px;
    background: linear-gradient(180deg, #17213c 0%, #090e1c 100%);
    border: 2.2px solid #f0c53c;
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.68), 0 0 22px rgba(240, 197, 60, 0.28);
    padding: 8px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}
  .phone-notch {{
    width: 34px;
    height: 4px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.45);
    margin: 0 auto 2px;
  }}
  .phone-card {{
    border-radius: 8px;
    background: rgba(17, 26, 49, 0.95);
    border: 1px solid rgba(148, 163, 184, 0.24);
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}
  .phone-card.gold {{
    border-color: rgba(240, 197, 60, 0.55);
  }}
  .phone-dock {{
    margin-top: auto;
    height: 20px;
    border-radius: 7px;
    background: rgba(7, 11, 22, 0.95);
    border: 1px solid rgba(148, 163, 184, 0.26);
    display: flex;
    align-items: center;
    justify-content: space-around;
    padding: 0 6px;
  }}
  .dock-dot {{
    width: 12px;
    height: 5px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.4);
  }}
  .dock-dot.active {{
    background: #f0c53c;
  }}
</style>
</head>
<body>
  <div class="banner">
    <div class="grid-overlay"></div>
    <div class="left">
      <div class="eyebrow">{eyebrow}</div>
      <div class="title"><span class="white">{title_white}</span> <span class="gold">{title_gold}</span></div>
      <div class="subtitle">{subtitle}</div>
      <div class="desc">{desc}</div>
      <div class="pills">
        {pill_html}
      </div>
    </div>
    <div class="right">
      <div class="desktop-frame">
        <div class="frame-top">
          <span class="dot-group"><span class="dot"></span>{device_badge}</span>
          <span>{status_right}</span>
        </div>
        <div class="panes">
          <div class="pane">
            <div class="rail-bar active"></div>
            <div class="rail-bar"></div>
            <div class="rail-bar"></div>
            <div class="rail-bar" style="margin-top:auto;"></div>
          </div>
          <div class="pane">
            <div class="canvas-hero">
              <div class="line-bright"></div>
              <div class="line-muted"></div>
            </div>
            <div class="canvas-cards">
              <div class="mini-card">
                <div class="mini-chip"></div>
                <div class="line-muted" style="width:85%;"></div>
              </div>
              <div class="mini-card">
                <div class="mini-chip gold"></div>
                <div class="line-muted" style="width:78%;"></div>
              </div>
            </div>
          </div>
          <div class="pane">
            <div class="insp-row mint"></div>
            <div class="insp-row"></div>
            <div class="insp-row"></div>
            <div class="insp-row"></div>
          </div>
        </div>
        <div class="frame-foot">
          <span>PYTEST · PLAYWRIGHT</span>
          <span>AGENTS · SKILLS</span>
        </div>
      </div>
      <div class="phone">
        <div class="phone-notch"></div>
        <div class="phone-card gold">
          <div class="line-bright" style="width:80%;"></div>
          <div class="line-muted" style="width:60%;"></div>
        </div>
        <div class="phone-card">
          <div class="mini-chip" style="width:36px;height:9px;"></div>
          <div class="line-muted" style="width:90%;"></div>
          <div class="line-muted" style="width:65%;"></div>
        </div>
        <div class="phone-dock">
          <span class="dock-dot active"></span>
          <span class="dock-dot"></span>
          <span class="dock-dot"></span>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def render_banner(
    *,
    config_path: Path = DEFAULT_CONFIG_PATH,
    out_path: Path = DEFAULT_OUT_PATH,
    overrides: dict[str, Any] | None = None,
) -> Path:
    cfg = load_branding_config(config_path)
    if overrides:
        for key, value in overrides.items():
            if value is not None:
                cfg[key] = value
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_content = build_banner_html(cfg)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1120, "height": 360}, device_scale_factor=2)
        page.set_content(html_content, wait_until="load")
        page.wait_for_timeout(150)
        # omit_background keeps the alpha channel outside the rounded corners.
        page.screenshot(path=str(out_path), omit_background=True)
        browser.close()
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render 1120x360 @ 2x 04. Documentation/header-banner.png")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH)
    parser.add_argument("--eyebrow", default=None)
    parser.add_argument("--title-white", default=None)
    parser.add_argument("--title-gold", default=None)
    parser.add_argument("--subtitle", default=None)
    parser.add_argument("--desc", default=None)
    args = parser.parse_args(argv)

    overrides = {
        "eyebrow": args.eyebrow,
        "title_white": args.title_white,
        "title_gold": args.title_gold,
        "subtitle": args.subtitle,
        "description": args.desc,
    }
    out = render_banner(config_path=args.config, out_path=args.out, overrides=overrides)
    print(f"Rendered {out} ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
