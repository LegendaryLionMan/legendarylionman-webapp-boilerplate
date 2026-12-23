//! Render repository branding and installable app icons with Chromium.
use crate::browser::{Browser, Network};
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use serde_json::json;
use std::{fs, path::Path};

#[derive(Deserialize)]
#[serde(default)]
struct Branding {
    eyebrow: String,
    title_white: String,
    title_gold: String,
    subtitle: String,
    description: String,
    pills: Vec<Pill>,
    version: String,
    device_badge: String,
    status_right: String,
    accent: String,
}

#[derive(Deserialize)]
#[serde(default)]
struct Pill {
    label: String,
    tone: String,
}

impl Default for Pill {
    fn default() -> Self {
        Self {
            label: String::new(),
            tone: "sky".into(),
        }
    }
}

impl Default for Branding {
    fn default() -> Self {
        Self {
            eyebrow: "MOBILE · TABLET · DESKTOP 3-PANE · HARNESS-AGNOSTIC".into(),
            title_white: "WEBAPP".into(),
            title_gold: "BOILERPLATE".into(),
            subtitle: "Cross-Device Web App & Optional Multimodal AI Studio".into(),
            description: "Rust and WebAssembly, optional MiniMax mmx, autonomous offline HTML and responsive layouts.".into(),
            pills: [
                ("Mobile · Tablet · Desktop", "sky"),
                ("Optional MiniMax M4 + H3", "pink"),
                ("Autonomous Offline HTML", "mint"),
                ("MIT · Rust", "gold"),
            ].into_iter().map(|(label,tone)| Pill { label: label.into(), tone: tone.into() }).collect(),
            version: env!("CARGO_PKG_VERSION").into(),
            device_badge: "3-PANE STUDIO · 127.0.0.1".into(),
            status_right: "0 CDNS · 0 OVERFLOW".into(),
            accent: "#f0c53c".into(),
        }
    }
}

fn escape(text: &str) -> String {
    text.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&#39;")
}

fn banner_html(config: &Branding) -> String {
    let eyebrow = escape(&config.eyebrow);
    let title_white = escape(&config.title_white);
    let title_gold = escape(&config.title_gold);
    let subtitle = escape(&config.subtitle);
    let desc = escape(&config.description);
    let device_badge = escape(&config.device_badge);
    let status_right = escape(&config.status_right);
    let version = escape(&config.version);
    let pill_html = config
        .pills
        .iter()
        .take(4)
        .map(|pill| {
            format!(
                r#"<span class="pill {}">{}</span>"#,
                escape(&pill.tone),
                escape(&pill.label)
            )
        })
        .collect::<Vec<_>>()
        .join("\n");
    format!(
        r###"<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title_white} {title_gold} · v{version}</title>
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
          <span>CARGO · CHROMIUM</span>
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
"###
    )
}

fn icon_html(size: u32, maskable: bool, accent: &str) -> String {
    let mark = if maskable { 280.0 } else { 320.0 };
    let scale = mark / 28.0;
    let offset = (512.0 - mark) / 2.0;
    let corner = if maskable { 0 } else { 112 };
    let accent = escape(accent);
    format!(
        r##"<!doctype html><html lang="en"><head><meta charset="utf-8"></head><body style="margin:0;background:transparent">
<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512" aria-hidden="true">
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
  <g transform="translate({offset:.2} {offset:.2}) scale({scale:.4})">
    <rect x="2" y="2" width="24" height="24" rx="7" fill="#f8fafc" fill-opacity="0.14" stroke="#f8fafc" stroke-width="1.8"/>
    <path d="M8 19L11.8 9h2.4L18 19h-2.5l-.8-2.4h-3.4L10.5 19H8zm4-4.4h2.1L13 11.4l-1 3.2z" fill="#f8fafc"/>
    <circle cx="20.2" cy="8.2" r="2.2" fill="{accent}"/>
  </g>
</svg></body></html>"##
    )
}

fn capture(
    browser: &mut Browser,
    html: &str,
    destination: &Path,
    width: u32,
    height: u32,
    scale: u32,
) -> Result<()> {
    let source = destination.with_extension("html");
    fs::write(&source, html)?;
    browser.call(
        "Emulation.setDeviceMetricsOverride",
        json!({
            "width":width, "height":height, "deviceScaleFactor":scale, "mobile":false
        }),
    )?;
    // Keep alpha outside the banner and rounded PWA icon corners.
    browser.call(
        "Emulation.setDefaultBackgroundColorOverride",
        json!({
            "color":{"r":0,"g":0,"b":0,"a":0}
        }),
    )?;
    let address = url::Url::from_file_path(&source)
        .map_err(|_| anyhow::anyhow!("Invalid temporary HTML path"))?;
    browser.open(address.as_str())?;
    browser.screenshot(destination)?;
    browser.clean()?;
    let png = fs::read(destination)?;
    ensure!(
        png.len() >= 26
            && png.starts_with(b"\x89PNG\r\n\x1a\n")
            && u32::from_be_bytes(png[16..20].try_into()?) == width * scale
            && u32::from_be_bytes(png[20..24].try_into()?) == height * scale,
        "Unexpected PNG or capture dimensions in {}",
        destination.display()
    );
    Ok(())
}

pub fn run(root: &Path) -> Result<()> {
    let config_file = root.join("tools/branding.json");
    let config: Branding = if config_file.is_file() {
        serde_json::from_slice(&fs::read(&config_file)?)?
    } else {
        Branding::default()
    };
    let temp = tempfile::tempdir()?;
    let mut browser = Browser::new(1120, 360, "dark", Network::Offline)?;

    let banner = root.join("04. Documentation/header-banner.png");
    let icons = root.join("site/icons");
    fs::create_dir_all(banner.parent().context("Banner directory missing")?)?;
    fs::create_dir_all(&icons)?;
    // Render first to isolated temporary files. Replace the deliverables after all captures succeed.
    capture(
        &mut browser,
        &banner_html(&config),
        &temp.path().join("header-banner.png"),
        1120,
        360,
        2,
    )?;
    let specs = [
        ("icon-192.png", 192, false),
        ("icon-512.png", 512, false),
        ("icon-maskable-512.png", 512, true),
        ("apple-touch-icon.png", 180, true),
    ];
    for (name, size, maskable) in specs {
        capture(
            &mut browser,
            &icon_html(size, maskable, &config.accent),
            &temp.path().join(name),
            size,
            size,
            1,
        )?;
    }
    fs::copy(temp.path().join("header-banner.png"), banner)?;
    for (name, _, _) in specs {
        fs::copy(temp.path().join(name), icons.join(name))?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn banner_uses_config_and_escapes_text() {
        let config = Branding {
            title_white: "New <Brand>".into(),
            title_gold: "Rust & WebAssembly".into(),
            version: "2.0.0".into(),
            pills: (0..5)
                .map(|index| Pill {
                    label: format!("Pill {index}"),
                    tone: "gold".into(),
                })
                .collect(),
            ..Branding::default()
        };
        let html = banner_html(&config);
        assert!(html.contains("New &lt;Brand&gt;"));
        assert!(html.contains("Rust &amp; WebAssembly"));
        assert!(html.contains("2.0.0"));
        assert!(html.contains("Pill 3"));
        assert!(!html.contains("Pill 4"));
    }

    #[test]
    fn maskable_icon_keeps_mark_in_safe_zone() {
        let any = icon_html(192, false, "#f0c53c");
        let maskable = icon_html(512, true, "#123456");
        assert!(any.contains("width=\"192\" height=\"192\""));
        assert!(any.contains("rx=\"112\""));
        assert!(maskable.contains("scale(10.0000)"));
        assert!(maskable.contains("rx=\"0\""));
        assert!(maskable.contains("fill=\"#123456\""));
    }
}
