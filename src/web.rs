use anyhow::{Context, Result, bail, ensure};
use base64::{Engine as _, engine::general_purpose::STANDARD};
use regex::Regex;
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs,
    io::{Read, Seek, SeekFrom, Write},
    path::{Component, Path},
};
use walkdir::WalkDir;

pub type Files = BTreeMap<String, Vec<u8>>;
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub site: String,
    pub pages: Vec<String>,
    pub wasm: Option<String>,
    pub bridge: Option<String>,
    pub formats: Vec<String>,
    pub layout: Option<String>,
}
pub fn relative(value: &str) -> Result<()> {
    ensure!(
        !value.is_empty()
            && !value.contains(['\\', ':', '\0'])
            && Path::new(value)
                .components()
                .all(|c| matches!(c, Component::Normal(_)))
            && !value.split('/').any(|p| p.starts_with('.') || p.is_empty()),
        "Unsafe path: {value}"
    );
    Ok(())
}
pub fn load(root: &Path) -> Result<Config> {
    let c: Config = toml::from_str(&fs::read_to_string(root.join("webapp.toml"))?)?;
    relative(&c.site)?;
    ensure!(
        !c.pages.is_empty() && !c.formats.is_empty(),
        "Specify pages and formats"
    );
    for p in &c.pages {
        relative(p)?;
        ensure!(p.ends_with(".html"), "Expected HTML page");
    }
    ensure!(
        c.formats
            .iter()
            .all(|s| matches!(s.as_str(), "html" | "pwa" | "native")),
        "Unknown format"
    );
    ensure!(
        c.wasm.is_some() == c.bridge.is_some(),
        "Specify both wasm and bridge, or neither"
    );
    for p in c.wasm.iter().chain(&c.bridge) {
        relative(p)?;
    }
    Ok(c)
}
pub fn mime(name: &str) -> &'static str {
    match name.rsplit('.').next().unwrap_or("") {
        "css" => "text/css",
        "html" => "text/html; charset=utf-8",
        "js" => "text/javascript",
        "json" => "application/json",
        "webmanifest" => "application/manifest+json",
        "svg" => "image/svg+xml",
        "jpg" | "jpeg" => "image/jpeg",
        "png" => "image/png",
        "ico" => "image/x-icon",
        "webp" => "image/webp",
        "gif" => "image/gif",
        "woff2" => "font/woff2",
        "woff" => "font/woff",
        "wasm" => "application/wasm",
        "avif" => "image/avif",
        "mp3" => "audio/mpeg",
        "mp4" => "video/mp4",
        _ => "application/octet-stream",
    }
}
pub fn gather(root: &Path, c: &Config, cache: &mut Option<(Vec<u8>, String)>) -> Result<Files> {
    relative(&c.site)?;
    let site = root.join(&c.site);
    ensure!(
        site.canonicalize()?.starts_with(root.canonicalize()?),
        "Site outside project"
    );
    let mut files = Files::new();
    for entry in WalkDir::new(&site) {
        let e = entry?;
        ensure!(
            !e.path().is_symlink(),
            "Symlink in site: {}",
            e.path().display()
        );
        if !e.file_type().is_file() {
            continue;
        }
        let key = e
            .path()
            .strip_prefix(&site)?
            .to_str()
            .context("Non-UTF8 site path")?
            .replace('\\', "/");
        relative(&key)?;
        ensure!(
            !matches!(
                key.rsplit('.').next(),
                Some("db" | "sqlite" | "sqlite3" | "key" | "pem" | "pfx" | "rs" | "py")
            ),
            "Private or source file in site: {key}"
        );
        files.insert(key, fs::read(e.path())?);
    }
    for p in &c.pages {
        ensure!(files.contains_key(p), "Missing entry {p}");
    }
    if let (Some(source), Some(bridge)) = (&c.wasm, &c.bridge) {
        let src = root.join(source);
        ensure!(
            src.canonicalize()?.starts_with(root.canonicalize()?),
            "WASM source outside project"
        );
        let mut hash = Sha256::new();
        for e in WalkDir::new(src.parent().context("Source directory")?).sort_by_file_name() {
            let e = e?;
            if e.file_type().is_file() && e.path().extension().is_some_and(|s| s == "rs") {
                hash.update(e.path().to_string_lossy().as_bytes());
                hash.update(fs::read(e.path())?);
            }
        }
        let digest = hash.finalize().to_vec();
        if cache.as_ref().is_none_or(|(k, _)| *k != digest) {
            let dir = tempfile::tempdir()?;
            let bytes = crate::wasm::compile(&src, &dir.path().join("app.wasm"))?;
            *cache = Some((digest, STANDARD.encode(bytes)));
        }
        let script = files.get_mut(bridge).context("Missing WASM bridge")?;
        *script = crate::wasm::inject(
            std::str::from_utf8(script)?,
            "__WEBAPP_WASM_BASE64__",
            &cache.as_ref().unwrap().1,
        )?
        .into_bytes();
    }
    if files.contains_key("sw.js") {
        let mut hash = Sha256::new();
        for (key, value) in &files {
            hash.update(key);
            hash.update(value);
        }
        let id = hash
            .finalize()
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect::<String>();
        let sw = files.get_mut("sw.js").unwrap();
        *sw = Regex::new(r"(?m)^const VERSION = [^;]+;")?
            .replace(
                std::str::from_utf8(sw)?,
                format!("const VERSION = '{}';", &id[..16]),
            )
            .into_owned()
            .into_bytes();
    }
    Ok(files)
}
pub fn strip_pwa(html: &str) -> String {
    Regex::new(r"(?s)<!-- PWA-BEGIN.*?<!-- PWA-END -->")
        .unwrap()
        .replace_all(html, "")
        .into_owned()
}
fn resolve<'a>(files: &'a Files, page: &str, link: &str) -> Result<(String, &'a [u8])> {
    ensure!(
        !link.contains([':', '\\']) && !link.starts_with('/'),
        "External or absolute resource: {link}"
    );
    let mut parts: Vec<_> = page.split('/').collect();
    parts.pop();
    for p in link.split(['?', '#']).next().unwrap().split('/') {
        match p {
            "." | "" => (),
            ".." => {
                parts.pop().context("Asset escapes site")?;
            }
            _ => parts.push(p),
        }
    }
    let key = parts.join("/");
    let data = files
        .get(&key)
        .with_context(|| format!("Missing resource {link} in {page}"))?;
    Ok((key, data))
}
fn data(files: &Files, page: &str, link: &str) -> Result<String> {
    if link.starts_with("data:") || link.starts_with('#') {
        return Ok(link.into());
    }
    let (key, bytes) = resolve(files, page, link)?;
    Ok(format!(
        "data:{};base64,{}",
        mime(&key),
        STANDARD.encode(bytes)
    ))
}
fn replace(
    input: &str,
    pattern: &str,
    callback: impl Fn(&regex::Captures<'_>) -> Result<String>,
) -> Result<String> {
    let re = Regex::new(pattern)?;
    let mut result = String::new();
    let mut end = 0;
    for cap in re.captures_iter(input) {
        let m = cap.get(0).unwrap();
        result.push_str(&input[end..m.start()]);
        result.push_str(&callback(&cap)?);
        end = m.end();
    }
    result.push_str(&input[end..]);
    Ok(result)
}
pub fn standalone(files: &Files, page: &str) -> Result<String> {
    let html = strip_pwa(std::str::from_utf8(
        files.get(page).context("Unknown page")?,
    )?);
    let html = replace(
        &html,
        r#"(?i)(<(?:img|source|video|audio|input)\b[^>]*?\s(?:src|poster)=)["']([^"']+)["']"#,
        |c| Ok(format!("{}\"{}\"", &c[1], data(files, page, &c[2])?)),
    )?;
    let html = replace(
        &html,
        r#"(?i)<link\b[^>]*\bhref=["']([^"']+)["'][^>]*>"#,
        |c| {
            let (name, bytes) = resolve(files, page, &c[1])?;
            if name.ends_with(".css") {
                let css = std::str::from_utf8(bytes)?;
                ensure!(
                    !css.to_ascii_lowercase().contains("@import"),
                    "Use local stylesheets without imports"
                );
                let css = replace(css, r#"(?i)url\(\s*["']?([^)"']+?)["']?\s*\)"#, |m| {
                    Ok(format!("url(\"{}\")", data(files, &name, &m[1])?))
                })?;
                Ok(format!("<style>{css}</style>"))
            } else {
                Ok(c[0].replace(&c[1], &data(files, page, &c[1])?))
            }
        },
    )?;
    let html = replace(
        &html,
        r#"(?i)<script\b[^>]*\bsrc=["']([^"']+)["'][^>]*>\s*</script>"#,
        |c| {
            let (_, bytes) = resolve(files, page, &c[1])?;
            Ok(format!(
                "<script>{}</script>",
                std::str::from_utf8(bytes)?.replace("</script", "<\\/script")
            ))
        },
    )?;
    ensure!(
        !Regex::new(r#"(?i)(?:\b(?:src|poster|srcset)\s*=\s*['"]|url\(\s*['"]?)(?:https?:)?//"#)?
            .is_match(&html),
        "External dependency in {page}"
    );
    Ok(html)
}
pub fn write(path: &Path, bytes: &[u8]) -> Result<()> {
    let parent = path
        .parent()
        .filter(|s| !s.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    fs::create_dir_all(parent)?;
    let mut temp = tempfile::NamedTempFile::new_in(parent)?;
    temp.write_all(bytes)?;
    temp.persist(path)?;
    Ok(())
}
const MAGIC: &[u8; 8] = b"WEBAPP02";
pub fn pack(path: &Path, files: &Files, index: &str) -> Result<()> {
    let mut payload = fs::read(std::env::current_exe()?)?;
    let data = serde_json::to_vec(&(index, files))?;
    payload.extend(&data);
    payload.extend((data.len() as u64).to_le_bytes());
    payload.extend(MAGIC);
    write(path, &payload)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(path, fs::Permissions::from_mode(0o755))?;
    }
    Ok(())
}
pub fn embedded() -> Result<Option<(String, Files)>> {
    let mut file = fs::File::open(std::env::current_exe()?)?;
    let len = file.seek(SeekFrom::End(-16))?;
    let mut tail = [0; 16];
    file.read_exact(&mut tail)?;
    if &tail[8..] != MAGIC {
        return Ok(None);
    }
    let size = u64::from_le_bytes(tail[..8].try_into()?);
    if size > len {
        bail!("Invalid webapp trailer");
    }
    file.seek(SeekFrom::Start(len - size))?;
    Ok(Some(serde_json::from_reader(file.take(size))?))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn autonomous() {
        let mut f = Files::new();
        f.insert(
            "sub/a.html".into(),
            br#"<link href="../x.css"><img src="pic.png"><script src="../a.js"></script>"#.to_vec(),
        );
        f.insert("x.css".into(), b"x{background:url(sub/pic.png)}".to_vec());
        f.insert("sub/pic.png".into(), vec![1]);
        f.insert("a.js".into(), b"void 0".to_vec());
        let s = standalone(&f, "sub/a.html").unwrap();
        assert_eq!(s.matches("data:image/png").count(), 2);
        assert!(s.contains("<script>void 0</script>"));
    }
    #[test]
    fn refusal() {
        for p in ["../secret", "https://bad/x", "//bad/x", "missing"] {
            assert!(resolve(&Files::new(), "index.html", p).is_err());
        }
        for p in ["../x", "a/.env", "a/../x", "C:/tmp", "/root", "./a"] {
            assert!(relative(p).is_err());
        }
    }
}
