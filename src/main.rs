mod branding;
mod browser;
mod documentation;
mod generator;
mod mmx;
mod qa;
mod server;
mod wasm;
mod web;
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::{
    fs,
    path::{Path, PathBuf},
};
fn option<'a>(args: &'a [String], key: &str) -> Option<&'a str> {
    args.iter()
        .position(|v| v == key)
        .and_then(|i| args.get(i + 1))
        .map(String::as_str)
}
fn has(args: &[String], key: &str) -> bool {
    args.iter().any(|a| a == key)
}
fn read_json(path: &Path) -> Result<Value> {
    Ok(serde_json::from_slice(
        &fs::read(path).with_context(|| path.display().to_string())?,
    )?)
}
fn root() -> Result<PathBuf> {
    std::env::current_dir()?
        .ancestors()
        .find(|p| p.join("webapp.toml").is_file())
        .map(Path::to_owned)
        .context("Run inside a project containing webapp.toml")
}
fn status(root: &Path, args: &[String]) -> Result<Value> {
    let path = root.join(option(args, "--file").unwrap_or("project-status.json"));
    let mut status = read_json(&path)?;
    if let Some(stage) = option(args, "--stage") {
        ensure!(
            matches!(stage, "00" | "01" | "02" | "03" | "04" | "05"),
            "Stage must be 00..05"
        );
        status["stage"] = stage.into();
    }
    if let Some(focus) = option(args, "--focus") {
        status["focus"] = focus.into();
    }
    if has(args, "--stage") || has(args, "--focus") {
        web::write(
            &path,
            format!("{}\n", serde_json::to_string_pretty(&status)?).as_bytes(),
        )?;
    }
    Ok(status)
}
fn audit(root: &Path) -> Result<()> {
    documentation::check(root)?;
    let a = root.join(".agents/skills");
    let b = root.join(".github/skills");
    for base in [&a, &b] {
        ensure!(fs::read_dir(base)?.count() == 9, "Expected nine skills");
        for name in [
            "boilerplate-contribute",
            "boilerplate-upgrade",
            "maintain-project-docs",
            "security-and-deps",
            "webapp-bootstrap",
            "webapp-mmx-multimodal",
            "webapp-mobile-tablet-ux",
            "webapp-qa-validation",
            "webapp-rust-wasm",
        ] {
            let rel = format!("{name}/SKILL.md");
            ensure!(
                fs::read_to_string(base.join(&rel))?.contains(&format!("name: {name}")),
                "Invalid {rel}"
            );
            ensure!(
                fs::read(a.join(&rel))? == fs::read(b.join(&rel))?,
                "Skill mismatch: {rel}"
            );
        }
    }
    let forbidden = regex::Regex::new(
        r"(?i)(?:[A-Z]:[\\/]+Users[\\/]+[a-z0-9._-]+[\\/]|[/](?:home|Users)[/][a-z0-9._-]+/|gh[pousr]_[A-Za-z0-9]{32,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----)",
    )?;
    for e in walkdir::WalkDir::new(root).into_iter().filter_entry(|e| {
        !matches!(
            e.file_name().to_str(),
            Some(
                ".git"
                    | "target"
                    | "dist"
                    | ".tmp"
                    | ".venv"
                    | "__pycache__"
                    | ".pytest_cache"
                    | "node_modules"
                    | ".mmx"
            )
        )
    }) {
        let e = e?;
        if !e.file_type().is_file() {
            continue;
        }
        let path = e.path();
        let ext = path
            .extension()
            .and_then(|s| s.to_str())
            .unwrap_or_default();
        ensure!(ext != "py", "Legacy source: {}", path.display());
        if matches!(
            ext,
            "rs" | "toml" | "yml" | "json" | "js" | "css" | "html" | "md"
        ) {
            let text = fs::read_to_string(path)?;
            ensure!(
                !forbidden.is_match(&text),
                "Private path or credential in {}",
                path.display()
            );
            if matches!(ext, "yml" | "js" | "html") {
                ensure!(
                    !text.contains("python -m webapp_starter")
                        && !text.contains("actions/setup-python"),
                    "Legacy command in {}",
                    path.display()
                );
            }
        }
    }
    println!("Project audit passed");
    Ok(())
}
fn build(root: &Path, args: &[String]) -> Result<PathBuf> {
    let mut c = web::load(root)?;
    if let Some(dir) = option(args, "--site-dir") {
        c.site = dir.into();
    }
    let files = web::gather(root, &c, &mut None)?;
    let state = status(root, &[])?;
    let slug = state["slug"].as_str().context("Missing slug")?;
    web::relative(slug)?;
    ensure!(!slug.contains('/'), "Invalid slug");
    let dist = root.join("dist");
    let mut first = None;
    let format = option(args, "--format").unwrap_or(&c.formats[0]);
    ensure!(
        format == "all" || c.formats.iter().any(|f| f == format),
        "Format {format} not enabled"
    );
    for f in c.formats.iter().filter(|f| format == "all" || *f == format) {
        match f.as_str() {
            "html" => {
                for (i, p) in c.pages.iter().enumerate() {
                    let path = if i == 0 {
                        option(args, "--out")
                            .or_else(|| option(args, "-o"))
                            .map(PathBuf::from)
                            .unwrap_or_else(|| dist.join(format!("{slug}-standalone.html")))
                    } else {
                        dist.join("pages").join(p)
                    };
                    let html = web::standalone(&files, p)?;
                    web::write(&path, html.as_bytes())?;
                    println!("{}", path.display());
                    first.get_or_insert(path);
                }
            }
            "pwa" => {
                ensure!(
                    files.contains_key("sw.js") && files.contains_key("manifest.webmanifest"),
                    "PWA requires manifest and service worker"
                );
                let dir = dist.join("pwa");
                let temp = tempfile::tempdir_in({
                    fs::create_dir_all(&dist)?;
                    &dist
                })?;
                for (name, data) in &files {
                    web::write(&temp.path().join(name), data)?;
                }
                if dir.exists() {
                    ensure!(dir.is_dir() && !dir.is_symlink(), "Unsafe PWA output");
                    let old = tempfile::tempdir_in(&dist)?;
                    let backup = old.path().join("previous");
                    fs::rename(&dir, &backup)?;
                    if let Err(e) = fs::rename(temp.path(), &dir) {
                        fs::rename(backup, &dir)?;
                        return Err(e.into());
                    }
                } else {
                    fs::rename(temp.path(), &dir)?;
                }
                println!("{}", dir.display());
                first.get_or_insert(dir);
            }
            "native" => {
                let exe = dist.join(format!("{slug}{}", std::env::consts::EXE_SUFFIX));
                web::pack(&exe, &files, &c.pages[0])?;
                println!("{}", exe.display());
                first.get_or_insert(exe);
            }
            _ => bail!("Unknown format"),
        }
    }
    first.context("No output")
}
fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let port = || -> Result<u16> {
        Ok(option(&args, "--port")
            .or_else(|| option(&args, "-p"))
            .unwrap_or("8765")
            .parse()?)
    };
    if let Some((index, files)) = web::embedded()? {
        return server::serve(server::bind(port()?)?, || Ok(files.clone()), &index, false);
    }
    let cmd = args.first().map(String::as_str).unwrap_or("help");
    let args = args.get(1..).unwrap_or_default();
    if cmd == "--version" {
        println!("{}", env!("CARGO_PKG_VERSION"));
        return Ok(());
    }
    if matches!(cmd, "--help" | "-h" | "help") {
        println!(
            "webapp-starter {}\n  status [--stage 00..05] [--focus TEXT]\n  doctor [--require-mmx] | models | mmx MODALITY [--prompt-file FILE] [--dry-run]\n  dev | serve [--port N] [--pwa]\n  build [--format html|pwa|native|all] [--out HTML]\n  audit | qa [--capture] | branding\n  bootstrap --name NAME --slug SLUG --dest PATH [--dry-run] [--without-mmx]\n  upgrade [--check|--plan|--apply] | fleet | harness",
            env!("CARGO_PKG_VERSION")
        );
        return Ok(());
    }
    let root = root()?;
    match cmd {
        "status" => println!("{}", serde_json::to_string_pretty(&status(&root, args)?)?),
        "doctor" => {
            let c = web::load(&root)?;
            let files = web::gather(&root, &c, &mut None)?;
            if has(args, "--strict") {
                for page in &c.pages {
                    web::standalone(&files, page)?;
                }
            }
            let version = mmx::version();
            ensure!(
                !has(args, "--require-mmx") || version.is_some(),
                "Install mmx >= 1.0.31"
            );
            println!(
                "{}",
                json!({"version":env!("CARGO_PKG_VERSION"),"pages":c.pages,"mmx":version,"formats":c.formats})
            );
        }
        "models" => println!("{}", mmx::MODELS),
        "mmx" => mmx::run(args)?,
        "build" => {
            build(&root, args)?;
        }
        "dev" | "serve" => server::dev(
            &root,
            port()?,
            option(args, "--dir")
                .or_else(|| option(args, "-d"))
                .map(String::from),
            has(args, "--pwa"),
        )?,
        "qa" => qa::run(&root, has(args, "--capture"))?,
        "branding" => branding::run(&root)?,
        "audit" => audit(&root)?,
        "bootstrap" | "upgrade" | "fleet" | "harness" => generator::run(&root, cmd, args)?,
        _ => bail!("Unknown command {cmd}. Try --help"),
    }
    Ok(())
}
