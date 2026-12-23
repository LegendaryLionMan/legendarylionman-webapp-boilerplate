use crate::{
    browser::{Browser, Network},
    server, web,
};
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::path::Path;
fn common(b: &mut Browser) -> Result<()> {
    b.until("document.readyState==='complete'")
        .context("Document not loaded")?;
    let overflow=b.eval(r#"(() => {
        const width = Math.max(document.documentElement.scrollWidth,document.body.scrollWidth);
        if (width <= innerWidth) return null;
        const nodes = [...document.body.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > innerWidth && !e.closest('[inert]')).slice(0,8);
        return {width,viewport:innerWidth,nodes:nodes.map(e=>e.id||e.className)};
    })()"#)?;
    ensure!(overflow.is_null(), "Horizontal overflow: {overflow}");
    let small=b.eval(r#"[...document.querySelectorAll('button,[role=button],a.primary-btn,.check-row')].filter(e=>{let r=e.getBoundingClientRect();return e.getClientRects().length && getComputedStyle(e).visibility!=='hidden' && (r.width<43.99||r.height<43.99)}).map(e=>e.id||e.className)"#)?;
    ensure!(small == json!([]), "Small targets: {small}");
    b.check("!!document.documentElement.lang && !!document.title && !!document.querySelector('meta[name=viewport]')")?;
    b.check(r#"[...document.querySelectorAll("button,input:not([type=hidden]),textarea,select")].every(e=>e.innerText?.trim()||e.labels?.length||e.getAttribute("aria-label")||e.getAttribute("aria-labelledby")||e.title)"#)?;
    b.check("matchMedia('(prefers-reduced-motion: reduce)').matches")?;
    b.clean()
}
fn studio(b: &mut Browser, width: u32) -> Result<()> {
    b.check(
        "!!document.querySelector('#right-inspector') && !!document.querySelector('#left-rail')",
    )?;
    b.check(&format!(
        "getComputedStyle(document.querySelector('#right-inspector')).position==='{}'",
        if width >= 1200 { "sticky" } else { "fixed" }
    ))?;
    b.check(&format!(
        "!!document.querySelector('.mobile-dock').offsetWidth === {}",
        width < 768
    ))?;
    b.check("!!document.querySelector('meta[name=theme-color]') && !!document.querySelector('meta[name=color-scheme]')")?;
    b.key("Tab", 9)?;
    b.check("document.activeElement!==document.body && document.activeElement.matches(':focus-visible')")?;
    b.key("3", 51)?;
    b.until("!document.querySelector('#view-offline').hidden")?;
    b.key("1", 49)?;
    b.until("!document.querySelector('#view-workspace').hidden")?;
    b.key("?", 191)?;
    b.until("document.querySelector('#shortcuts-modal').open")?;
    b.key("Escape", 27)?;
    b.until("!document.querySelector('#shortcuts-modal').open")?;
    let theme = b.eval("document.documentElement.dataset.theme")?;
    b.key("t", 84)?;
    ensure!(
        b.eval("document.documentElement.dataset.theme")? != theme,
        "Theme did not change"
    );
    b.key("t", 84)?;
    b.key("t", 84)?;
    if width >= 1024 {
        let before =
            b.eval("document.querySelector('#sidebar-toggle-btn').getAttribute('aria-expanded')")?;
        b.key("[", 219)?;
        ensure!(
            b.eval("document.querySelector('#sidebar-toggle-btn').getAttribute('aria-expanded')")?
                != before,
            "Rail did not toggle"
        );
        b.key("[", 219)?;
    }
    if width < 1200 {
        b.click("document.querySelector('#inspector-toggle-btn')")?;
        b.until("!document.querySelector('#right-inspector').inert")?;
        b.key("Escape", 27)?;
        b.until("document.querySelector('#right-inspector').inert")?;
    }
    b.eval("document.querySelector('#starter-checklist input').click()")?;
    b.check("document.querySelector('#checklist-progress').textContent.startsWith('1')")?;
    b.reload()?;
    b.check("document.querySelector('#starter-checklist input').checked")?;
    b.eval("document.querySelector('#reset-checklist-btn').click()")?;
    b.check("!document.querySelector('#starter-checklist input').checked")?;
    b.clean()
}
pub fn run(root: &Path, capture: bool) -> Result<()> {
    let c = web::load(root)?;
    let files = web::gather(root, &c, &mut None)?;
    let studio_layout = c.layout.as_deref() == Some("studio");
    let dir = tempfile::tempdir()?;
    let output = root.join("qa_screenshots");
    if capture {
        std::fs::create_dir_all(&output)?;
    }
    if c.formats.iter().any(|f| f == "html") {
        for (i, p) in c.pages.iter().enumerate() {
            let path = dir.path().join(format!("page{i}.html"));
            std::fs::write(&path, web::standalone(&files, p)?)?;
            let uri = url::Url::from_file_path(&path).map_err(|_| anyhow::anyhow!("File URL"))?;
            for (w, h, label) in [
                (360, 800, "01_mobile_dark"),
                (390, 844, "02_mobile_light"),
                (768, 1024, "03_tablet_portrait"),
                (1024, 768, "04_tablet_landscape"),
                (1440, 900, "05_desktop_3pane"),
            ] {
                println!("Offline {p} {w}x{h}");
                let mut b = Browser::new(
                    w,
                    h,
                    if w == 390 { "light" } else { "dark" },
                    Network::Offline,
                )?;
                b.open(uri.as_str())?;
                if studio_layout && i == 0 && (w == 390 || w == 1024) {
                    b.key("t", 84)?;
                    if w == 1024 {
                        b.key("t", 84)?;
                    }
                }
                common(&mut b)?;
                b.check("!document.querySelector('link[rel=manifest]')")?;
                if capture && i == 0 {
                    if studio_layout {
                        b.key("Escape", 27)?;
                    }
                    b.screenshot(&output.join(format!("{label}.png")))?;
                }
                if studio_layout && i == 0 {
                    studio(&mut b, w)?;
                    if w == 1440
                        && b.eval("!!document.querySelector('#top-tab-models')?.offsetWidth")?
                            == true
                    {
                        b.key("2", 50)?;
                        b.until("!document.querySelector('#view-models').hidden")?;
                        if capture {
                            b.key("Escape", 27)?;
                            b.screenshot(&output.join("06_desktop_models_offline.png"))?;
                        }
                    }
                }
                ensure!(
                    !b.requests
                        .iter()
                        .any(|url| url.starts_with("https:") || url.starts_with("http:")),
                    "External request in offline HTML"
                );
                b.clean()?;
            }
        }
    }
    if c.formats.iter().any(|f| f == "pwa") {
        let listener = server::bind(0)?;
        let addr = listener.server_addr();
        let deployed = files
            .into_iter()
            .map(|(k, v)| (format!("demo/{k}"), v))
            .collect::<web::Files>();
        ensure!(
            deployed.contains_key("demo/index.html"),
            "Missing PWA entry"
        );
        let next = std::sync::Arc::new(std::sync::atomic::AtomicBool::new(false));
        let switch = next.clone();
        std::thread::spawn(move || {
            server::serve(
                listener,
                || {
                    let mut files = deployed.clone();
                    if switch.load(std::sync::atomic::Ordering::Acquire) {
                        let worker = files
                            .get_mut("demo/sw.js")
                            .context("Missing service worker")?;
                        *worker = String::from_utf8(worker.clone())?
                            .replace("const VERSION = '", "const VERSION = 'update-")
                            .into_bytes();
                        files
                            .get_mut("demo/index.html")
                            .context("Missing shell")?
                            .extend_from_slice(b"<p id='update-probe' hidden>Updated</p>");
                    }
                    Ok(files)
                },
                "demo/index.html",
                false,
            )
        });
        let mut b = Browser::new(768, 1024, "dark", Network::LocalOnly)?;
        b.open(&format!("http://{addr}/demo/index.html"))?;
        common(&mut b)?;
        b.until("!!document.querySelector('link[rel=manifest]') && !!navigator.serviceWorker.controller")?;
        b.check("navigator.serviceWorker.controller.scriptURL.endsWith('/demo/sw.js')")?;
        if studio_layout {
            b.check("!document.getElementById('update-probe')")?;
            next.store(true, std::sync::atomic::Ordering::Release);
            b.eval("navigator.serviceWorker.ready.then(r=>r.update()).then(()=>true)")?;
            b.until(
                "caches.keys().then(keys=>keys.some(k=>k.includes('update-')) && keys.length===1)",
            )?;
        }
        b.call(
            "Network.emulateNetworkConditions",
            json!({"offline":true,"latency":0,"downloadThroughput":0,"uploadThroughput":0}),
        )?;
        b.reload()?;
        common(&mut b)?;
        if studio_layout {
            b.check("!!document.getElementById('update-probe')")?;
            b.key("3", 51)?;
            b.until("!document.querySelector('#view-offline').hidden")?;
        }
        b.clean()?;
        println!("Installed PWA, subpath and offline reload OK");
    }
    Ok(())
}
