//! Project lifecycle tooling shared by the standalone Rust CLI.
use anyhow::{Context, Result, anyhow, bail, ensure};
use regex::Regex;
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::Write;
use std::path::{Component, Path, PathBuf};
use std::process::{Command, Output};
use std::time::{SystemTime, UNIX_EPOCH};
use walkdir::WalkDir;

const REPO: &str = "LegendaryLionMan/legendarylionman-webapp-boilerplate";
const STATUS: &str = "project-status.json";
const BRANDING: &str = "tools/branding.json";
const MANIFEST: &str = "tools/boilerplate-manifest.json";
const SIBLINGS: &str = "tools/siblings.json";
const TAGS: &str = "refs/boilerplate/tags";
const PROJECTS: &str = "04. Documentation/PROJECTS.md";

type Changes = BTreeMap<PathBuf, Option<Vec<u8>>>;

struct Args {
    options: BTreeMap<String, String>,
    flags: BTreeSet<String>,
    action: Option<String>,
}

impl Args {
    fn parse(args: &[String], values: &[&str], flags: &[&str]) -> Result<Self> {
        let mut parsed = Self {
            options: BTreeMap::new(),
            flags: BTreeSet::new(),
            action: None,
        };
        let mut iter = args.iter();
        while let Some(arg) = iter.next() {
            if values.contains(&arg.as_str()) {
                let value = iter
                    .next()
                    .filter(|v| !v.starts_with("--"))
                    .with_context(|| format!("{arg} requires a value"))?;
                ensure!(
                    parsed.options.insert(arg.clone(), value.clone()).is_none(),
                    "Repeated {arg}"
                );
            } else if flags.contains(&arg.as_str()) {
                ensure!(parsed.flags.insert(arg.clone()), "Repeated {arg}");
            } else if !arg.starts_with('-') && parsed.action.is_none() {
                parsed.action = Some(arg.clone());
            } else {
                bail!("Unexpected argument: {arg}");
            }
        }
        Ok(parsed)
    }

    fn value(&self, key: &str) -> Option<&str> {
        self.options.get(key).map(String::as_str)
    }

    fn required(&self, key: &str) -> Result<&str> {
        self.value(key)
            .with_context(|| format!("{key} is required"))
    }

    fn has(&self, key: &str) -> bool {
        self.flags.contains(key)
    }

    fn root(&self, default: &Path) -> PathBuf {
        self.value("--root")
            .map(PathBuf::from)
            .unwrap_or_else(|| default.to_owned())
    }

    fn mode<'a>(&self, choices: &[&'a str]) -> Result<&'a str> {
        let modes: Vec<_> = choices.iter().copied().filter(|c| self.has(c)).collect();
        ensure!(modes.len() == 1, "Choose one of {}", choices.join(", "));
        Ok(modes[0])
    }
}

fn read_json(path: &Path) -> Result<Value> {
    serde_json::from_slice(&fs::read(path)?)
        .with_context(|| format!("Invalid JSON at {}", path.display()))
}

fn json_bytes(value: &Value) -> Result<Vec<u8>> {
    let mut bytes = serde_json::to_vec_pretty(value)?;
    bytes.push(b'\n');
    Ok(bytes)
}

fn report(value: &Value) -> Result<()> {
    println!("{}", serde_json::to_string_pretty(value)?);
    Ok(())
}

fn field<'a>(value: &'a Value, key: &str) -> &'a str {
    value[key].as_str().unwrap_or("")
}

fn today() -> String {
    // Civil Gregorian date from whole UTC days since Unix epoch.
    let days = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs() as i64
        / 86400;
    let z = days + 719468;
    let era = z / 146097;
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let mut year = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let day = doy - (153 * mp + 2) / 5 + 1;
    let month = if mp < 10 { mp + 3 } else { mp - 9 };
    year += i64::from(month <= 2);
    format!("{year:04}-{month:02}-{day:02}")
}

fn optional_file(path: &Path) -> Result<Option<Vec<u8>>> {
    match fs::symlink_metadata(path) {
        Ok(meta) if meta.is_file() && !meta.file_type().is_symlink() => Ok(Some(fs::read(path)?)),
        Ok(_) => bail!("Expected regular file at {}", path.display()),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(e) => Err(e.into()),
    }
}

fn safe_path(root: &Path, relative: &str) -> Result<PathBuf> {
    let path = Path::new(relative);
    ensure!(
        path.components().all(|c| matches!(c, Component::Normal(_))),
        "Unsafe path {relative}"
    );
    let mut current = root.to_path_buf();
    for component in path.components() {
        current.push(component);
        if let Ok(meta) = fs::symlink_metadata(&current) {
            ensure!(
                !meta.file_type().is_symlink(),
                "Refusing symbolic link at {}",
                current.display()
            );
        }
    }
    Ok(current)
}

fn write_atomic(path: &Path, bytes: &[u8]) -> Result<()> {
    let parent = path.parent().context("Target has no parent")?;
    fs::create_dir_all(parent)?;
    let mut file = tempfile::NamedTempFile::new_in(parent)?;
    if let Ok(metadata) = fs::metadata(path) {
        file.as_file().set_permissions(metadata.permissions())?;
    }
    file.write_all(bytes)?;
    file.persist(path).map_err(|e| e.error)?;
    Ok(())
}

fn replace_file(path: &Path, bytes: Option<&[u8]>) -> Result<()> {
    if let Some(bytes) = bytes {
        write_atomic(path, bytes)
    } else if path.exists() {
        fs::remove_file(path)?;
        Ok(())
    } else {
        Ok(())
    }
}

fn apply_changes(changes: &Changes) -> Result<()> {
    let originals: Changes = changes
        .keys()
        .map(|p| optional_file(p).map(|b| (p.clone(), b)))
        .collect::<Result<_>>()?;
    let mut committed = Vec::new();
    for (path, data) in changes {
        if let Err(error) = replace_file(path, data.as_deref()) {
            let mut rollback = Vec::new();
            for done in committed.into_iter().rev() {
                if let Err(e) = replace_file(done, originals[done].as_deref()) {
                    rollback.push(format!("{}: {e}", done.display()));
                }
            }
            ensure!(
                rollback.is_empty(),
                "{error}; rollback failed: {}",
                rollback.join(", ")
            );
            return Err(error.context(format!("Failed writing {}", path.display())));
        }
        committed.push(path.as_path());
    }
    Ok(())
}

fn git(root: &Path, args: &[&str]) -> Result<Output> {
    Command::new("git")
        .arg("-C")
        .arg(root)
        .args(args)
        .env("GIT_TERMINAL_PROMPT", "0")
        .env("GIT_HTTP_LOW_SPEED_LIMIT", "100")
        .env("GIT_HTTP_LOW_SPEED_TIME", "20")
        .output()
        .context("Git command failed to start")
}

fn git_ok(root: &Path, args: &[&str]) -> Result<Vec<u8>> {
    let result = git(root, args)?;
    ensure!(
        result.status.success(),
        "git {} failed: {}",
        args[0],
        String::from_utf8_lossy(&result.stderr).trim()
    );
    Ok(result.stdout)
}

fn git_text(root: &Path, args: &[&str]) -> Option<String> {
    git(root, args)
        .ok()
        .filter(|o| o.status.success())
        .and_then(|o| String::from_utf8(o.stdout).ok())
        .map(|s| s.trim().to_owned())
        .filter(|s| !s.is_empty())
}

fn resolve(root: &Path, reference: &str) -> Option<String> {
    git_text(
        root,
        &[
            "rev-parse",
            "--verify",
            "--end-of-options",
            &format!("{reference}^{{commit}}"),
        ],
    )
}

fn show(root: &Path, rev: &str, path: &str) -> Result<Option<Vec<u8>>> {
    let out = git(root, &["show", &format!("{rev}:{path}")])?;
    if out.status.success() {
        return Ok(Some(out.stdout));
    }
    // A genuinely absent path can be an upstream addition/deletion. A Git
    // object read failure must never masquerade as an upstream deletion.
    let tree = git_ok(
        root,
        &["--literal-pathspecs", "ls-tree", "-z", rev, "--", path],
    )?;
    ensure!(tree.is_empty(), "Could not read upstream blob {rev}:{path}");
    Ok(None)
}

fn semver(text: &str) -> Option<(u64, u64, u64)> {
    let text = text.trim().trim_start_matches('v');
    let parts: Vec<_> = text.split('.').collect();
    if parts.len() != 3
        || parts.iter().any(|p| {
            p.is_empty()
                || (p.len() > 1 && p.starts_with('0'))
                || !p.bytes().all(|b| b.is_ascii_digit())
        })
    {
        return None;
    }
    Some((
        parts[0].parse().ok()?,
        parts[1].parse().ok()?,
        parts[2].parse().ok()?,
    ))
}

fn version_string(version: (u64, u64, u64)) -> String {
    format!("{}.{}.{}", version.0, version.1, version.2)
}

fn latest_version(root: &Path, offline: bool, remote: &str) -> Option<String> {
    let raw = if offline && !Path::new(remote).is_dir() {
        git_text(root, &["for-each-ref", "--format=%(refname:strip=3)", TAGS])
    } else {
        git_text(root, &["ls-remote", "--tags", remote]).map(|s| {
            s.lines()
                .filter_map(|line| line.split_once("refs/tags/").map(|(_, tag)| tag))
                .collect::<Vec<_>>()
                .join("\n")
        })
    }?;
    raw.lines().filter_map(semver).max().map(version_string)
}

fn field_alias<'a>(entry: &'a Value, names: &[&str]) -> &'a Value {
    names
        .iter()
        .map(|k| &entry[*k])
        .find(|v| !v.is_null() && v.as_str() != Some(""))
        .unwrap_or(&Value::Null)
}

fn entry_repo(entry: &Value) -> &str {
    field_alias(entry, &["repo", "repository", "repositorio", "repositório"])
        .as_str()
        .unwrap_or("")
}

fn lineage(state: &Value) -> Option<Value> {
    let block = &state["boilerplate"];
    let entries: Vec<_> = if let Some(entries) = block.as_array() {
        entries.iter().collect()
    } else {
        vec![block]
    };
    entries
        .iter()
        .find(|e| {
            e.is_object()
                && (entry_repo(e).eq_ignore_ascii_case(REPO)
                    || (entries.len() == 1 && entry_repo(e).is_empty()))
        })
        .map(|e| {
            let revision = field_alias(e, &["revision", "revisao", "revisão", "sha"]);
            let version = field_alias(e, &["version", "versao", "versão"])
                .as_str()
                .and_then(semver)
                .map(version_string);
            json!({
                "repo": REPO, "version": version,
                "revision": if revision.is_null() { &state["template_revision"] } else { revision },
                "verified": e["verified"], "source_revision": e["source_revision"],
                "synced_at": field_alias(e, &["synced_at", "sincronizado_em", "data"]),
                "pending": e["pending"],
            })
        })
}

fn put_lineage(state: &mut Value, entry: Value) {
    state["template_revision"] = entry["revision"].clone();
    if let Some(entries) = state["boilerplate"].as_array_mut() {
        let sole_entry = entries.len() == 1;
        entries.retain(|e| {
            !(entry_repo(e).eq_ignore_ascii_case(REPO)
                || (sole_entry && e.is_object() && entry_repo(e).is_empty()))
        });
        entries.insert(0, entry);
    } else {
        state["boilerplate"] = entry;
    }
}

fn manifest_matches(manifest: &Value, category: &str, path: &str) -> bool {
    manifest[category]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(Value::as_str)
        .any(|p| {
            if let Some(prefix) = p.strip_suffix("/**") {
                path == prefix || path.starts_with(&format!("{prefix}/"))
            } else if let Some((before, after)) = p.split_once('*') {
                path.starts_with(before) && path.ends_with(after)
            } else {
                p == path
            }
        })
}

fn category<'a>(manifest: &Value, path: &str) -> &'a str {
    ["project_owned", "managed", "merge"]
        .into_iter()
        .find(|c| manifest_matches(manifest, c, path))
        .unwrap_or("unclassified")
}

fn validate_manifest(manifest: &Value) -> Result<()> {
    for key in ["project_owned", "managed", "merge"] {
        ensure!(
            manifest[key]
                .as_array()
                .is_some_and(|a| a.iter().all(Value::is_string)),
            "Invalid manifest category: {key}"
        );
    }
    Ok(())
}

fn html(text: &str) -> String {
    text.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&#39;")
}

fn substituted(text: &str, pattern: &str, replacement: &str) -> String {
    Regex::new(pattern)
        .expect("static regex")
        .replace_all(text, regex::NoExpand(replacement))
        .into_owned()
}

fn replace_marked(text: &str, tag: &str, body: &str) -> String {
    let pattern = format!(r"(?s)<!-- {tag}:start[^>]*-->.*?<!-- {tag}:end -->");
    substituted(text, &pattern, body)
}

fn checkout_root(root: &Path) -> bool {
    git_text(root, &["rev-parse", "--show-toplevel"])
        .map(PathBuf::from)
        .and_then(|path| path.canonicalize().ok())
        .zip(root.canonicalize().ok())
        .is_some_and(|(git_root, root)| git_root == root)
}

fn clean_template_revision(root: &Path, version: &str) -> Option<String> {
    if !checkout_root(root) {
        return None;
    }
    let head = resolve(root, "HEAD")?;
    if !git(root, &["status", "--porcelain"])
        .ok()?
        .stdout
        .is_empty()
    {
        return None;
    }
    let origin = git_text(root, &["remote", "get-url", "origin"])
        .unwrap_or_default()
        .to_lowercase();
    let same_origin = origin
        .trim_end_matches(".git")
        .ends_with(&REPO.to_lowercase());
    if same_origin && git_text(root, &["branch", "-r", "--contains", &head]).is_some() {
        return Some(head);
    }
    if same_origin && resolve(root, &format!("v{version}")).as_deref() == Some(&head) {
        return Some(head);
    }
    // A verified local upstream tag also supports fixture/mirror repositories.
    None
}

fn bootstrap_changes(
    root: &Path,
    args: &Args,
    source_revision: Option<String>,
) -> Result<(Changes, Value)> {
    let name = args.required("--name")?.trim();
    let slug = args.required("--slug")?;
    let owner = args.value("--github-user").unwrap_or("LegendaryLionMan");
    let description = args
        .value("--description")
        .unwrap_or("Cross-device web application");
    let version = args.value("--version").unwrap_or("0.1.0");
    ensure!(
        !name.is_empty()
            && name.chars().count() <= 80
            && !name.chars().any(char::is_control)
            && !name.contains(['<', '>'])
            && !name.contains("*/"),
        "Invalid project name"
    );
    ensure!(
        slug.len() >= 2
            && slug.len() <= 50
            && slug != "webapp-starter"
            && Regex::new(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")?.is_match(slug),
        "Invalid project slug"
    );
    ensure!(
        owner.len() <= 39 && Regex::new(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")?.is_match(owner),
        "Invalid GitHub owner"
    );
    ensure!(
        semver(version).is_some() && !version.starts_with('v'),
        "Expected MAJOR.MINOR.PATCH"
    );
    ensure!(
        !description.trim().is_empty()
            && description.chars().count() <= 300
            && !description.chars().any(char::is_control),
        "Invalid description"
    );
    let state = read_json(&root.join(STATUS))?;
    ensure!(
        state["kind"] == "template" && state["boilerplate"].is_null(),
        "Bootstrap runs once on a fresh Rust template"
    );
    ensure!(
        root.join("Cargo.toml").is_file(),
        "Rust template is required"
    );
    let manifest = read_json(&root.join(MANIFEST))?;
    validate_manifest(&manifest)?;
    let old_branding = read_json(&root.join(BRANDING))?;
    let old_version = field(&old_branding, "version");
    ensure!(semver(old_version).is_some(), "Invalid template version");
    let revision = args
        .value("--upstream-revision")
        .map(|r| {
            ensure!(
                checkout_root(root),
                "Upstream revision requires an actual Git checkout"
            );
            let resolved =
                resolve(root, r).context("Specified upstream revision does not exist")?;
            ensure!(
                resolve(root, "HEAD").as_deref() == Some(&resolved),
                "Upstream revision must be the current HEAD"
            );
            ensure!(
                git_ok(root, &["status", "--porcelain"])?.is_empty(),
                "Upstream revision cannot verify a modified checkout"
            );
            Ok::<String, anyhow::Error>(resolved)
        })
        .transpose()?
        .or(source_revision);
    let app_repo = format!("{owner}/{slug}");
    let without_mmx = args.has("--without-mmx");
    let mut changes = Changes::new();
    let put = |changes: &mut Changes, path: &str, bytes: Vec<u8>| -> Result<()> {
        changes.insert(safe_path(root, path)?, Some(bytes));
        Ok(())
    };
    let mut fresh_state = json!({
        "kind": "project", "name": name, "slug": slug, "stage": "00",
        "focus": "Replace 00. Requirements/REQUIREMENTS.md with your product brief and acceptance criteria.",
        "github": {"repository": app_repo},
        "mmx_enabled": !without_mmx,
    });
    put_lineage(
        &mut fresh_state,
        json!({
            "repo": REPO, "version": old_version, "revision": revision,
            "source_revision": if checkout_root(root) { resolve(root, "HEAD") } else { None },
            "verified": revision.is_some(), "synced_at": today()
        }),
    );
    put(&mut changes, STATUS, json_bytes(&fresh_state)?)?;
    let title: Vec<_> = name.split_whitespace().collect();
    let branding = json!({
        "eyebrow": args.value("--eyebrow").unwrap_or("MOBILE · TABLET · DESKTOP 3-PANE · OFFLINE-READY"),
        "title_white": title[0].to_uppercase(),
        "title_gold": if title.len() > 1 { title[1..].join(" ").to_uppercase() } else { "STUDIO".to_owned() },
        "subtitle": name, "description": description,
        "pills": [{"label": "Mobile · Tablet · Desktop", "tone": "sky"},
            {"label": if without_mmx { "Rust + WebAssembly" } else { "Optional MiniMax M4 + H3" }, "tone": "pink"},
            {"label": "Autonomous Offline HTML", "tone": "mint"},
            {"label": format!("v{version} · MIT"), "tone": "gold"}],
        "version": version, "device_badge": format!("{} · 127.0.0.1", slug.to_uppercase()),
        "status_right": "0 CDNS · 0 OVERFLOW",
    });
    put(&mut changes, BRANDING, json_bytes(&branding)?)?;
    if root.join(SIBLINGS).is_file() {
        put(
            &mut changes,
            SIBLINGS,
            json_bytes(&json!({"schema_version": 1, "boilerplate_repo": REPO, "siblings": []}))?,
        )?;
    }
    if root.join(PROJECTS).is_file() {
        put(
            &mut changes,
            PROJECTS,
            b"# Projects\n\nNo derived projects are registered yet.\n".to_vec(),
        )?;
    }
    let short: String = name.chars().take(12).collect();
    let mut webmanifest = read_json(&root.join("site/manifest.webmanifest"))?;
    webmanifest["name"] = json!(name);
    webmanifest["short_name"] = json!(short);
    webmanifest["description"] = json!(description);
    put(
        &mut changes,
        "site/manifest.webmanifest",
        json_bytes(&webmanifest)?,
    )?;
    for entry in WalkDir::new(root.join("site")).follow_links(false) {
        let entry = entry?;
        if !entry.file_type().is_file() {
            continue;
        }
        let relative = entry
            .path()
            .strip_prefix(root)?
            .to_string_lossy()
            .replace('\\', "/");
        if !matches!(
            entry.path().extension().and_then(|s| s.to_str()),
            Some("html" | "css" | "js")
        ) {
            continue;
        }
        let original = fs::read_to_string(entry.path())?;
        let safe_name = if relative.ends_with(".html") {
            html(name)
        } else {
            name.to_owned()
        };
        let mut updated = original
            .replace("WebApp Starter", &safe_name)
            .replace(
                "webapp_starter_theme",
                &format!("{}_theme", slug.replace('-', "_")),
            )
            .replace(
                "webapp_starter_checklist",
                &format!("{}_checklist", slug.replace('-', "_")),
            )
            .replace(
                "dist/webapp-starter-standalone.html",
                &format!("dist/{slug}-standalone.html"),
            );
        if relative == "site/index.html" {
            updated = updated.replace(
                &format!("brand-meta\">v{old_version}"),
                &format!("brand-meta\">v{version}"),
            );
            updated = substituted(
                &updated,
                r#"<meta name="description" content="[^"]*">"#,
                &format!(
                    "<meta name=\"description\" content=\"{}\">",
                    html(description)
                ),
            );
            updated = replace_marked(&updated, "template-only", "");
            if without_mmx {
                updated =
                    updated.replace("data-mmx-enabled=\"true\"", "data-mmx-enabled=\"false\"");
            }
        }
        if relative == "site/sw.js" {
            updated = updated.replace(
                "const APP = 'webapp-starter';",
                &format!("const APP = '{slug}';"),
            );
        }
        if updated != original {
            put(&mut changes, &relative, updated.into_bytes())?;
        }
    }
    // Rust and the inline theme boot script must use the same project-local keys.
    let app = root.join("web/app.rs");
    if app.is_file() {
        let original = fs::read_to_string(app)?;
        let updated = original
            .replace(
                "webapp_starter_theme",
                &format!("{}_theme", slug.replace('-', "_")),
            )
            .replace(
                "webapp_starter_checklist",
                &format!("{}_checklist", slug.replace('-', "_")),
            );
        if updated != original {
            put(&mut changes, "web/app.rs", updated.into_bytes())?;
        }
    }
    let cargo = fs::read_to_string(root.join("Cargo.toml"))?;
    let cargo = substituted(
        &cargo,
        r#"(?m)^version[ \t]*=[ \t]*"[^"]+"[ \t]*\r?$"#,
        &format!("version = \"{version}\""),
    );
    put(&mut changes, "Cargo.toml", cargo.into_bytes())?;
    if root.join("Cargo.lock").is_file() {
        let lock = fs::read_to_string(root.join("Cargo.lock"))?;
        let lock = substituted(
            &lock,
            r#"name = "webapp-starter"\r?\nversion = "[^"]+""#,
            &format!("name = \"webapp-starter\"\nversion = \"{version}\""),
        );
        put(&mut changes, "Cargo.lock", lock.into_bytes())?;
    }
    if root.join("README.md").is_file() {
        let original = fs::read_to_string(root.join("README.md"))?.replace("\r\n", "\n");
        let intro = format!(
            "<p align=\"center\">\n  <img src=\"04.%20Documentation/header-banner.png\" alt=\"{}\" width=\"100%\">\n</p>\n\n<h1 align=\"center\">{}</h1>\n\n<p align=\"center\">{}<br>\n  Built with the <a href=\"https://github.com/{REPO}\">WebApp Boilerplate</a>.\n</p>",
            html(name),
            html(name),
            html(description)
        );
        let mut updated = original
            .replace(REPO, &app_repo)
            .replace(old_version, version);
        updated = replace_marked(&updated, "project-intro", &intro);
        updated = replace_marked(
            &updated,
            "template-onboarding",
            "### Set Up This Project\n\nBuild and verify with `cargo test`. Use `cargo run -- upgrade version` to check upstream lineage.",
        );
        updated = substituted(
            &updated,
            r"(?s)## Built with This Boilerplate\n.*?<!-- siblings:end -->.*?\n---\n\n",
            "",
        );
        updated = substituted(
            &updated,
            r##"[ \t]*<a href="#built-with-this-boilerplate">[^<]*</a> ·\n"##,
            "",
        );
        // The project release badges use its repository; the boilerplate documentation links stay canonical.
        updated = updated.replace(
            &format!("https://github.com/{app_repo}\">WebApp Boilerplate"),
            &format!("https://github.com/{REPO}\">WebApp Boilerplate"),
        );
        put(&mut changes, "README.md", updated.into_bytes())?;
    }
    if !args.has("--keep-changelog") && root.join("CHANGELOG.md").is_file() {
        let changelog = format!(
            "# Changelog\n\nAll notable changes to **{name}** are documented in this file.\n\n## [Unreleased]\n\n## [v{version}] - {}\n\n### Added\n\n- Initialized {name} from the WebApp Boilerplate.\n",
            today()
        );
        put(&mut changes, "CHANGELOG.md", changelog.into_bytes())?;
    }
    for (relative, marker, fresh) in [
        (
            "03. Testing/TESTING.md",
            "<!-- project-evidence-log -->",
            "\n\n## Project evidence\n\nInitial verification pending.\n",
        ),
        (
            "03. Testing/BUG_REPORT.md",
            "<!-- project-bug-log -->",
            "\n\n## Active findings\n\n*(No open findings.)*\n\n## Finding details\n\n## Debug sessions\n",
        ),
    ] {
        if let Ok(original) = fs::read_to_string(root.join(relative))
            && let Some((head, _)) = original.split_once(marker)
        {
            put(
                &mut changes,
                relative,
                format!("{head}{marker}{fresh}").into_bytes(),
            )?;
        }
    }
    Ok((changes, fresh_state))
}

fn copy_template(root: &Path, destination: &Path) -> Result<()> {
    let excluded = [
        ".git",
        "target",
        "dist",
        ".tmp",
        ".venv",
        "venv",
        "node_modules",
        ".pytest_cache",
        "__pycache__",
        ".mmx",
        ".meta",
        ".idea",
    ];
    let eligible = if checkout_root(root) {
        Some(
            String::from_utf8(git_ok(
                root,
                &[
                    "ls-files",
                    "-z",
                    "--cached",
                    "--others",
                    "--exclude-standard",
                ],
            )?)?
            .split('\0')
            .filter(|p| !p.is_empty())
            .map(str::to_owned)
            .collect::<BTreeSet<_>>(),
        )
    } else {
        None
    };
    let walk = WalkDir::new(root)
        .follow_links(false)
        .into_iter()
        .filter_entry(|e| {
            let name = e.file_name().to_string_lossy().to_lowercase();
            e.depth() == 0
                || (!excluded.contains(&e.file_name().to_str().unwrap_or(""))
                    && (!name.starts_with(".env") || name == ".env.example")
                    && !name.starts_with("credentials.")
                    && !name.starts_with("secrets.")
                    && !name.starts_with("id_rsa")
                    && !name.starts_with("id_ed25519")
                    && !name.contains("service-account")
                    && !matches!(name.as_str(), "token.json" | ".pypirc" | ".npmrc")
                    && !matches!(
                        e.path().extension().and_then(|s| s.to_str()),
                        Some(
                            "pem"
                                | "key"
                                | "pfx"
                                | "p12"
                                | "jks"
                                | "kdbx"
                                | "db"
                                | "sqlite"
                                | "sqlite3"
                                | "log"
                                | "bak"
                                | "tmp"
                        )
                    ))
        });
    for entry in walk {
        let entry = entry?;
        ensure!(
            !entry.file_type().is_symlink(),
            "Refusing to copy symbolic link {}",
            entry.path().display()
        );
        let target = destination.join(entry.path().strip_prefix(root)?);
        if entry.file_type().is_dir() {
            fs::create_dir_all(target)?;
        } else if entry.file_type().is_file() {
            let relative = entry
                .path()
                .strip_prefix(root)?
                .to_string_lossy()
                .replace('\\', "/");
            if eligible
                .as_ref()
                .is_none_or(|paths| paths.contains(&relative))
            {
                fs::copy(entry.path(), target)?;
            }
        }
    }
    Ok(())
}

fn bootstrap(root: &Path, args: &[String]) -> Result<()> {
    let args = Args::parse(
        args,
        &[
            "--root",
            "--dest",
            "--name",
            "--slug",
            "--description",
            "--github-user",
            "--eyebrow",
            "--version",
            "--origin",
            "--upstream-revision",
        ],
        &[
            "--without-mmx",
            "--with-mmx",
            "--keep-changelog",
            "--dry-run",
            "--render-banner",
        ],
    )?;
    ensure!(args.action.is_none(), "Unexpected bootstrap argument");
    ensure!(
        !(args.has("--without-mmx") && args.has("--with-mmx")),
        "Choose at most one mmx mode"
    );
    let root = args.root(root).canonicalize()?;
    let version = read_json(&root.join(BRANDING))?["version"]
        .as_str()
        .context("Missing version")?
        .to_owned();
    let source_revision = clean_template_revision(&root, &version);
    let (changes, state) = bootstrap_changes(&root, &args, source_revision)?;
    let origin = args
        .value("--origin")
        .map(str::to_owned)
        .unwrap_or_else(|| {
            format!(
                "https://github.com/{}.git",
                state["github"]["repository"].as_str().unwrap_or_default()
            )
        });
    let dest = args.value("--dest").map(PathBuf::from);
    if let Some(dest) = &dest {
        ensure!(
            !dest.exists(),
            "Destination already exists: {}",
            dest.display()
        );
        let parent = dest
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or_else(|| Path::new("."));
        let parent = parent
            .canonicalize()
            .context("Destination parent must exist")?;
        let name = dest
            .file_name()
            .context("Destination requires a directory name")?;
        let final_dest = parent.join(name);
        // A separate tree cannot be staged underneath its source (would copy itself).
        ensure!(
            !parent.starts_with(&root) || parent == root.join(".tmp"),
            "Destination must be outside template or directly inside its .tmp directory"
        );
        if !args.has("--dry-run") {
            let staging = tempfile::Builder::new()
                .prefix(".webapp-bootstrap-")
                .tempdir_in(&parent)?;
            copy_template(&root, staging.path())?;
            let remapped: Changes = changes
                .iter()
                .map(|(p, b)| Ok((staging.path().join(p.strip_prefix(&root)?), b.clone())))
                .collect::<Result<_>>()?;
            apply_changes(&remapped)?;
            git_ok(staging.path(), &["init", "-b", "main"])?;
            git_ok(staging.path(), &["remote", "add", "origin", &origin])?;
            ensure!(
                !final_dest.exists(),
                "Destination unexpectedly created concurrently"
            );
            fs::rename(staging.path(), &final_dest)?;
        }
    } else if !args.has("--dry-run") {
        // Preserve an already configured project remote unless explicitly overridden.
        let previous = git_text(&root, &["remote", "get-url", "origin"]);
        let change_origin = args.value("--origin").is_some()
            || previous.as_ref().is_some_and(|url| {
                url.to_lowercase()
                    .trim_end_matches(".git")
                    .ends_with(&REPO.to_lowercase())
            });
        apply_changes(&changes)?;
        if change_origin && root.join(".git").exists() {
            let mode = if previous.is_some() { "set-url" } else { "add" };
            git_ok(&root, &["remote", mode, "origin", &origin])
                .context("Project initialized; setting origin failed")?;
        }
    }
    report(&json!({
        "dry_run": args.has("--dry-run"), "name": state["name"], "slug": state["slug"],
        "mmx_enabled": state["mmx_enabled"], "lineage": state["boilerplate"],
        "origin": origin, "destination": dest, "touched_files": changes.keys().map(|p| p.strip_prefix(&root).unwrap_or(p)).collect::<Vec<_>>(),
    }))?;
    if args.has("--render-banner") && !args.has("--dry-run") {
        let working = dest.as_deref().unwrap_or(&root);
        let result = Command::new(std::env::current_exe()?)
            .current_dir(working)
            .args(["branding"])
            .status()?;
        ensure!(
            result.success(),
            "Project initialized; branding render failed"
        );
    }
    Ok(())
}

fn remote_url(args: &Args) -> String {
    args.value("--remote-url")
        .map(str::to_owned)
        .unwrap_or_else(|| format!("https://github.com/{REPO}.git"))
}

fn fetch_upstream(root: &Path, args: &Args) -> Result<()> {
    if args.has("--offline") && args.value("--remote-url").is_none() {
        return Ok(());
    }
    let remote = remote_url(args);
    if args.has("--offline") {
        ensure!(
            Path::new(&remote).is_dir(),
            "Offline mode requires an existing local --remote-url path"
        );
    }
    git_ok(
        root,
        &[
            "fetch",
            "--no-tags",
            "--",
            &remote,
            &format!("+refs/tags/*:{TAGS}/*"),
        ],
    )?;
    Ok(())
}

fn locate_ref(root: &Path, reference: &str) -> Result<String> {
    if let Some(version) = semver(reference) {
        return resolve(root, &format!("{TAGS}/v{}", version_string(version))).context(
            "Upstream release tag is absent. Fetch it with --remote-url or use a commit SHA",
        );
    }
    ensure!(!reference.starts_with('-'), "Invalid reference");
    resolve(root, reference).with_context(|| format!("Unknown revision {reference}"))
}

fn revision_version(root: &Path, revision: &str) -> Result<String> {
    let data =
        show(root, revision, BRANDING)?.context("No branding configuration at target revision")?;
    let value: Value = serde_json::from_slice(&data)?;
    let version = semver(field(&value, "version")).context("Missing target version")?;
    Ok(version_string(version))
}

fn version_status(current: Option<&Value>, latest: Option<&str>, template: bool) -> &'static str {
    let Some(current) = current else {
        return "untracked";
    };
    if current["verified"] == false {
        return "unverified";
    }
    if current["pending"].is_object() {
        return "partial";
    }
    let Some(version) = semver(field(current, "version")) else {
        return "untracked";
    };
    if version.0 < 2 && latest.and_then(semver).is_some_and(|v| v.0 >= 2) && !template {
        return "migration-pending";
    }
    match latest.and_then(semver).map(|target| version.cmp(&target)) {
        Some(std::cmp::Ordering::Equal) => "up-to-date",
        Some(std::cmp::Ordering::Less) => "update-available",
        Some(std::cmp::Ordering::Greater) => "ahead",
        None => "remote-unavailable",
    }
}

fn version_info(root: &Path, args: &Args) -> Result<()> {
    let state = read_json(&root.join(STATUS))?;
    let is_template = state["kind"] == "template";
    let current = if is_template {
        Some(
            json!({"version": read_json(&root.join(BRANDING))?["version"], "revision": resolve(root, "HEAD"), "verified": true}),
        )
    } else {
        lineage(&state)
    };
    let latest = latest_version(root, args.has("--offline"), &remote_url(args));
    let status = version_status(
        current.as_ref(),
        latest.as_deref(),
        is_template || root.join("Cargo.toml").is_file(),
    );
    report(&json!({
        "project_name": state["name"], "boilerplate_repo": REPO, "lineage": current,
        "current_version": current.as_ref().map(|c| &c["version"]),
        "current_revision": current.as_ref().map(|c| &c["revision"]), "latest_version": latest,
        "status": status, "verified": current.as_ref().map(|c| &c["verified"]),
    }))
}

fn adopt(root: &Path, args: &Args) -> Result<()> {
    let version = args.required("--version")?;
    let version = version_string(semver(version).context("Invalid baseline version")?);
    fetch_upstream(root, args)?;
    let mut state = read_json(&root.join(STATUS))?;
    ensure!(
        state["kind"] != "template",
        "Adoption is for derived projects"
    );
    let revision = locate_ref(root, args.value("--revision").unwrap_or(&version))?;
    ensure!(
        revision_version(root, &revision)? == version,
        "Baseline version does not match revision"
    );
    let entry = json!({"repo": REPO, "version": version, "revision": revision, "verified": true, "synced_at": today()});
    put_lineage(&mut state, entry.clone());
    write_atomic(&safe_path(root, STATUS)?, &json_bytes(&state)?)?;
    report(&entry)
}

fn normalize_newlines(bytes: &[u8]) -> Vec<u8> {
    if let Ok(text) = std::str::from_utf8(bytes)
        && !text.contains('\0')
    {
        return text.replace("\r\n", "\n").into_bytes();
    }
    bytes.to_vec()
}

fn equal_bytes(left: Option<&[u8]>, right: Option<&[u8]>) -> bool {
    match (left, right) {
        (Some(l), Some(r)) => normalize_newlines(l) == normalize_newlines(r),
        (None, None) => true,
        _ => false,
    }
}

fn merge_file(ours: &[u8], base: &[u8], theirs: &[u8]) -> Result<Option<Vec<u8>>> {
    for bytes in [ours, base, theirs] {
        if std::str::from_utf8(bytes).is_err() || bytes.contains(&0) {
            return Ok(None);
        }
    }
    let directory = tempfile::tempdir()?;
    for (name, bytes) in [("ours", ours), ("base", base), ("theirs", theirs)] {
        fs::write(directory.path().join(name), normalize_newlines(bytes))?;
    }
    let result = git(
        directory.path(),
        &["merge-file", "-p", "ours", "base", "theirs"],
    )?;
    if !result.status.success() {
        return Ok(None);
    }
    if ours.windows(2).any(|w| w == b"\r\n") {
        let merged = String::from_utf8(result.stdout)?.replace('\n', "\r\n");
        Ok(Some(merged.into_bytes()))
    } else {
        Ok(Some(result.stdout))
    }
}

fn verify(root: &Path, args: &Args) -> Result<()> {
    fetch_upstream(root, args)?;
    let mut state = read_json(&root.join(STATUS))?;
    let current = lineage(&state).context("No boilerplate lineage; run upgrade adopt")?;
    let version = field(&current, "version");
    let rev = locate_ref(root, args.value("--revision").unwrap_or(version))?;
    let data = show(root, &rev, MANIFEST)?.context("Revision has no manifest")?;
    let manifest: Value = serde_json::from_slice(&data)?;
    validate_manifest(&manifest)?;
    let files = git_ok(root, &["ls-tree", "-r", "--name-only", "-z", &rev])?;
    let mut differing = Vec::new();
    let mut compared = 0;
    for file in String::from_utf8(files)?
        .split('\0')
        .filter(|p| !p.is_empty() && category(&manifest, p) == "managed")
    {
        let local = optional_file(&safe_path(root, file)?)?;
        let upstream = show(root, &rev, file)?;
        if local.is_some() {
            compared += 1;
            if !equal_bytes(local.as_deref(), upstream.as_deref()) {
                differing.push(file.to_owned());
            }
        }
    }
    let matches = compared > 0 && differing.is_empty();
    report(
        &json!({"matched_revision": if matches { Some(&rev) } else { None }, "compared": compared, "differing": differing}),
    )?;
    ensure!(
        matches,
        "Managed files do not prove this baseline; choose an explicit baseline with upgrade adopt"
    );
    if args.has("--write") {
        let entry = json!({"repo": REPO, "version": revision_version(root, &rev)?, "revision": rev, "verified": true, "synced_at": today()});
        put_lineage(&mut state, entry);
        write_atomic(&safe_path(root, STATUS)?, &json_bytes(&state)?)?;
    }
    Ok(())
}

fn upgrade_files(root: &Path, args: &Args) -> Result<()> {
    let mode = args.mode(&["--check", "--plan", "--apply"])?;
    let mut state = read_json(&root.join(STATUS))?;
    let current = lineage(&state).context("No recorded lineage. Run upgrade adopt first")?;
    if mode == "--apply" {
        ensure!(
            git_ok(root, &["status", "--porcelain"])?.is_empty(),
            "Commit or stash local changes before applying upgrades"
        );
        ensure!(
            current["verified"] != false || args.value("--from").is_some(),
            "Unverified baseline; verify or select an explicit --from revision"
        );
    }
    fetch_upstream(root, args)?;
    let from = if let Some(from) = args.value("--from") {
        locate_ref(root, from)?
    } else {
        let rev = field(&current, "revision");
        locate_ref(
            root,
            if rev.is_empty() {
                field(&current, "version")
            } else {
                rev
            },
        )?
    };
    let to_arg = args
        .value("--to")
        .map(str::to_owned)
        .or_else(|| latest_version(root, true, &remote_url(args)))
        .context("No target provided and no upstream tags found")?;
    let to = locate_ref(root, &to_arg)?;
    let target_version = revision_version(root, &to)?;
    let from_version = revision_version(root, &from)?;
    ensure!(
        semver(&target_version) >= semver(&from_version),
        "Upgrade target precedes baseline"
    );
    let upstream_manifest =
        show(root, &to, MANIFEST)?.context("Target lacks boilerplate manifest")?;
    let manifest: Value = serde_json::from_slice(&upstream_manifest)?;
    validate_manifest(&manifest)?;
    let local_manifest = read_json(&root.join(MANIFEST))?;
    validate_manifest(&local_manifest)?;
    let raw = git_ok(
        root,
        &[
            "diff",
            "--name-only",
            "-z",
            "--no-renames",
            &from,
            &to,
            "--",
        ],
    )?;
    let names = String::from_utf8(raw)?;
    let mut categories: BTreeMap<&str, Vec<String>> = BTreeMap::new();
    let mut changes = Changes::new();
    let mut conflicts = Vec::new();
    let mut kept_local = Vec::new();
    for path in names.split('\0').filter(|p| !p.is_empty()) {
        // A project-owned classification in either manifest protects app content.
        let class = if category(&local_manifest, path) == "project_owned" {
            "project_owned"
        } else {
            category(&manifest, path)
        };
        categories.entry(class).or_default().push(path.to_owned());
        if !matches!(class, "managed" | "merge") || (class == "merge" && args.has("--managed-only"))
        {
            continue;
        }
        let local_path = safe_path(root, path)?;
        let ours = optional_file(&local_path)?;
        let base = show(root, &from, path)?;
        let theirs = show(root, &to, path)?;
        if equal_bytes(ours.as_deref(), theirs.as_deref()) {
            continue;
        }
        if equal_bytes(ours.as_deref(), base.as_deref()) {
            changes.insert(local_path, theirs);
        } else if ours.is_none() && base.is_some() {
            kept_local.push(path.to_owned()); // Preserve intentional deletion.
        } else if let (Some(ours), Some(base), Some(theirs)) = (&ours, &base, &theirs) {
            if let Some(merged) = merge_file(ours, base, theirs)? {
                changes.insert(local_path, Some(merged));
            } else {
                conflicts.push(path.to_owned());
            }
        } else {
            // Includes upstream deletion of a customized file and add/add collisions.
            conflicts.push(path.to_owned());
        }
    }
    let changelog = show(root, &to, "CHANGELOG.md")?
        .map(|b| String::from_utf8_lossy(&b).into_owned())
        .unwrap_or_default();
    let pending = if args.has("--managed-only") {
        categories.get("merge").cloned().unwrap_or_default()
    } else {
        Vec::new()
    };
    let result = json!({
        "from_ref": from, "to_ref": to, "from_version": from_version, "to_version": target_version,
        "changes": categories, "conflict": conflicts, "kept_local": kept_local, "pending_merge": pending,
        "changelog": changelog,
    });
    if mode != "--apply" {
        return report(&result);
    }
    report(&result)?;
    ensure!(
        conflicts.is_empty(),
        "Upgrade has conflicts; working tree was not modified"
    );
    ensure!(
        root.join("Cargo.toml").is_file() && show(root, &from, "Cargo.toml")?.is_some(),
        "Rust migration pending: a v1 Python baseline needs a dedicated migration"
    );
    let branch = args
        .value("--branch")
        .map(str::to_owned)
        .unwrap_or_else(|| format!("chore/boilerplate-upgrade-v{target_version}"));
    if git_text(root, &["branch", "--show-current"]).as_deref() != Some(&branch) {
        git_ok(root, &["switch", "-c", &branch])?;
    }
    let entry = if pending.is_empty() {
        json!({"repo": REPO, "version": target_version, "revision": to, "verified": true, "source_revision": current["source_revision"], "synced_at": today()})
    } else {
        json!({"repo": REPO, "version": from_version, "revision": from, "verified": true, "source_revision": current["source_revision"], "synced_at": today(),
            "pending": {"version": target_version, "revision": to, "paths": pending}})
    };
    put_lineage(&mut state, entry);
    changes.insert(safe_path(root, STATUS)?, Some(json_bytes(&state)?));
    apply_changes(&changes)?;
    println!("Applied upgrade on {branch}");
    Ok(())
}

const START: &str = "<!-- legendarylionman-standards:start -->";
const END: &str = "<!-- legendarylionman-standards:end -->";

fn newline_of(text: &str) -> &str {
    if text.contains("\r\n") {
        "\r\n"
    } else if text.contains('\r') && !text.contains('\n') {
        "\r"
    } else {
        "\n"
    }
}

fn marker_span(text: &str, start: &str, end: &str) -> Result<Option<(usize, usize)>> {
    let starts: Vec<_> = text.match_indices(start).collect();
    let ends: Vec<_> = text.match_indices(end).collect();
    if starts.is_empty() && ends.is_empty() {
        return Ok(None);
    }
    ensure!(
        starts.len() == 1 && ends.len() == 1,
        "Broken or duplicate markers: {start}, {end}"
    );
    ensure!(starts[0].0 < ends[0].0, "End marker precedes start marker");
    Ok(Some((starts[0].0, ends[0].0 + end.len())))
}

fn update_harness(existing: &str, rules: &str, uninstall: bool) -> Result<String> {
    let newline = newline_of(existing);
    let span = marker_span(existing, START, END)?;
    if uninstall {
        let Some((start, end)) = span else {
            return Ok(existing.to_owned());
        };
        let mut before = &existing[..start];
        let mut after = &existing[end..];
        if let Some(rest) = after.strip_prefix(newline) {
            after = rest;
        } else if after.is_empty() && before.ends_with(&format!("{newline}{newline}")) {
            return Ok(before[..before.len() - 2 * newline.len()].to_owned());
        }
        if after.is_empty() && before.ends_with(&format!("{newline}{newline}")) {
            before = &before[..before.len() - newline.len()];
        }
        return Ok(format!("{before}{after}"));
    }
    let body = rules
        .trim()
        .lines()
        .map(str::trim_end)
        .collect::<Vec<_>>()
        .join(newline);
    let block = format!("{START}{newline}{body}{newline}{END}");
    if let Some((start, end)) = span {
        return Ok(format!("{}{block}{}", &existing[..start], &existing[end..]));
    }
    if existing.is_empty() || existing == "\u{feff}" {
        Ok(format!("{existing}{block}{newline}"))
    } else if existing.ends_with(['\r', '\n']) {
        Ok(format!("{existing}{newline}{block}{newline}"))
    } else {
        Ok(format!("{existing}{newline}{newline}{block}"))
    }
}

fn harness(root: &Path, args: &[String]) -> Result<()> {
    let args = Args::parse(
        args,
        &["--home", "--source", "--root"],
        &["--include-hermes", "--dry-run", "--check", "--uninstall"],
    )?;
    ensure!(args.action.is_none(), "Unexpected harness argument");
    ensure!(
        !(args.has("--check") && args.has("--uninstall")),
        "Choose --check or --uninstall"
    );
    #[allow(deprecated)]
    let home = args
        .value("--home")
        .map(PathBuf::from)
        .or_else(std::env::home_dir)
        .context("Cannot locate home directory")?;
    let source = args
        .value("--source")
        .map(PathBuf::from)
        .unwrap_or_else(|| args.root(root).join("04. Documentation/HARNESS-RULES.md"));
    let rules = fs::read_to_string(source)?;
    let mut targets = vec![
        ("antigravity_gemini", ".gemini/GEMINI.md"),
        ("claude_code", ".claude/CLAUDE.md"),
        ("codex", ".codex/AGENTS.md"),
        ("opencode", ".config/opencode/AGENTS.md"),
        ("kilocode", ".kilocode/rules/legendarylionman-standards.md"),
    ];
    if args.has("--include-hermes") {
        targets.push(("hermes", ".hermes/SOUL.md"));
    }
    let mut statuses = BTreeMap::new();
    let mut failed = false;
    for (name, relative) in targets {
        let path = home.join(relative);
        let result = (|| -> Result<&str> {
            let existing = optional_file(&path)?;
            let text = std::str::from_utf8(existing.as_deref().unwrap_or_default())?;
            let updated = update_harness(text, &rules, args.has("--uninstall"))?;
            if text == updated {
                return Ok(if args.has("--check") {
                    "ok"
                } else {
                    "unchanged"
                });
            }
            if args.has("--check") {
                return Ok("out_of_sync");
            }
            if !args.has("--dry-run") {
                write_atomic(&path, updated.as_bytes())?;
            }
            Ok(match (args.has("--dry-run"), args.has("--uninstall")) {
                (true, true) => "would_remove",
                (true, false) => "would_update",
                (false, true) => "removed",
                (false, false) => "installed",
            })
        })();
        let status = match result {
            Ok(status) => {
                failed |= status == "out_of_sync";
                format!("{status} ({})", path.display())
            }
            Err(error) => {
                failed = true;
                format!("error ({}): {error}", path.display())
            }
        };
        statuses.insert(name, status);
    }
    report(&json!(statuses))?;
    ensure!(
        !failed,
        "One or more harness files could not be verified or updated"
    );
    Ok(())
}

fn load_siblings(root: &Path) -> Result<Value> {
    let registry = read_json(&root.join(SIBLINGS))?;
    let entries = registry["siblings"]
        .as_array()
        .context("Invalid sibling registry")?;
    let mut seen = BTreeSet::new();
    for entry in entries {
        for key in ["repo", "title", "relation", "branch", "summary"] {
            ensure!(
                !field(entry, key).is_empty(),
                "Sibling registry missing {key}"
            );
        }
        ensure!(
            matches!(field(entry, "relation"), "derived" | "adopted"),
            "Invalid sibling relation"
        );
        ensure!(
            seen.insert(field(entry, "repo").to_lowercase()),
            "Duplicate sibling repository"
        );
    }
    Ok(registry)
}

fn entries(registry: &Value) -> &[Value] {
    registry["siblings"]
        .as_array()
        .map(Vec::as_slice)
        .unwrap_or_default()
}

fn banner_url(entry: &Value) -> Option<String> {
    let banner = entry["banner"].as_str()?;
    let escaped: String = banner
        .bytes()
        .map(|b| {
            if b.is_ascii_alphanumeric() || b"-_.~/".contains(&b) {
                (b as char).to_string()
            } else {
                format!("%{b:02X}")
            }
        })
        .collect();
    Some(format!(
        "https://raw.githubusercontent.com/{}/{}/{}",
        field(entry, "repo"),
        field(entry, "branch"),
        escaped
    ))
}

fn repo_url(entry: &Value) -> String {
    format!("https://github.com/{}", field(entry, "repo"))
}

fn created_version(entry: &Value) -> Option<String> {
    entry["created_from"]
        .as_str()
        .and_then(semver)
        .map(version_string)
}

fn render_readme(registry: &Value) -> String {
    let mut rows = Vec::new();
    for entry in entries(registry) {
        let url = repo_url(entry);
        let title = field(entry, "title");
        let summary = field(entry, "summary");
        let image = if let Some(banner) = banner_url(entry) {
            format!(
                "      <a href=\"{url}\">\n        <img src=\"{banner}\" alt=\"{title} banner\" width=\"420\">\n      </a>"
            )
        } else {
            format!("      <a href=\"{url}\"><strong>{title}</strong></a>")
        };
        let relation = if let Some(version) = created_version(entry) {
            format!("<code>boilerplate v{version}</code>")
        } else {
            "<code>adopted</code> (reference, no lineage yet)".to_owned()
        };
        let demo = entry["homepage"]
            .as_str()
            .map(|url| format!(" · <a href=\"{url}\">live demo</a>"))
            .unwrap_or_default();
        rows.push(format!("  <tr>\n    <td width=\"440\" align=\"center\" valign=\"middle\">\n{image}\n    </td>\n    <td valign=\"middle\">\n      <p><strong><a href=\"{url}\">{title}</a></strong> — {relation}{demo}</p>\n      <p>{summary}</p>\n    </td>\n  </tr>"));
    }
    format!(
        "Public repositories built with or adopted into this boilerplate (registry: [`04. Documentation/PROJECTS.md`](04.%20Documentation/PROJECTS.md); private repositories are listed only with the owner's opt-in):\n\n<table>\n{}\n</table>",
        rows.join("\n")
    )
}

fn render_projects(registry: &Value) -> String {
    let mut lines = vec![
        "| Project | Repository | Relation | Created From | Live Demo | Banner |".to_owned(),
        "| :--- | :--- | :--- | :--- | :--- | :--- |".to_owned(),
    ];
    for entry in entries(registry) {
        let title = field(entry, "title");
        let repo = field(entry, "repo");
        let relation = field(entry, "relation");
        let url = repo_url(entry);
        let created = created_version(entry)
            .map(|v| format!("`v{v}`"))
            .unwrap_or("No lineage yet".to_owned());
        let demo = entry["homepage"]
            .as_str()
            .map(|url| format!("[Pages]({url})"))
            .unwrap_or("—".to_owned());
        let banner = banner_url(entry)
            .map(|url| format!("![{title} banner]({url})"))
            .unwrap_or("—".to_owned());
        lines.push(format!(
            "| **{title}** | [{repo}]({url}) | `{relation}` | {created} | {demo} | {banner} |"
        ));
    }
    lines.join("\n")
}

fn render_related(registry: &Value, repo: &str) -> Result<String> {
    let entry = entries(registry)
        .iter()
        .find(|e| field(e, "repo").eq_ignore_ascii_case(repo))
        .context("Repository is not registered")?;
    let origin = created_version(entry)
        .map(|v| format!("created from boilerplate `v{v}`"))
        .unwrap_or("adopted into the boilerplate family as a reference project".to_owned());
    let mut lines = vec![
        format!("This project is {origin}."),
        "".to_owned(),
        "| Repository | What it is |".to_owned(),
        "| :--- | :--- |".to_owned(),
        format!(
            "| [**WebApp Boilerplate**](https://github.com/{REPO}) | Reusable GitHub template for offline-capable web apps with Rust and WebAssembly. |"
        ),
    ];
    for other in entries(registry) {
        if !field(other, "repo").eq_ignore_ascii_case(repo) {
            lines.push(format!(
                "| [{}]({}) | {} |",
                field(other, "title"),
                repo_url(other),
                field(other, "summary")
            ));
        }
    }
    Ok(lines.join("\n"))
}

fn replace_body(text: &str, tag: &str, body: &str, append: bool) -> Result<String> {
    let start = format!("<!-- {tag}:start -->");
    let end = format!("<!-- {tag}:end -->");
    let newline = newline_of(text);
    let block = format!(
        "{start}{newline}{}{newline}{end}",
        body.replace('\n', newline)
    );
    if let Some((left, right)) = marker_span(text, &start, &end)? {
        Ok(format!("{}{block}{}", &text[..left], &text[right..]))
    } else if append {
        Ok(format!(
            "{}{newline}{newline}---{newline}{newline}## Related repos{newline}{newline}{block}{newline}",
            text.trim_end_matches(['\r', '\n'])
        ))
    } else {
        Ok(text.to_owned())
    }
}

fn registry_command(root: &Path, args: &Args) -> Result<()> {
    let mode = args.mode(&["--check", "--write"])?;
    let registry = load_siblings(root)?;
    let mut changes = Changes::new();
    for (path, tag, body) in [
        ("README.md", "siblings", render_readme(&registry)),
        (PROJECTS, "siblings-table", render_projects(&registry)),
    ] {
        let path = safe_path(root, path)?;
        let current = fs::read_to_string(&path)?;
        let expected = replace_body(&current, tag, &body, false)?;
        if current != expected {
            changes.insert(path, Some(expected.into_bytes()));
        }
    }
    if mode == "--write" {
        apply_changes(&changes)?;
    } else {
        ensure!(
            changes.is_empty(),
            "Registry files are stale; run upgrade registry --write"
        );
    }
    println!("Registry in sync.");
    Ok(())
}

fn related_command(root: &Path, args: &Args) -> Result<()> {
    let mode = args.mode(&["--check", "--write"])?;
    let registry = load_siblings(root)?;
    let repo = args.required("--repo")?;
    let dir = PathBuf::from(args.required("--dir")?);
    let readme_path = safe_path(&dir, "README.md")?;
    let current = fs::read_to_string(&readme_path)?;
    let expected = replace_body(
        &current,
        "related-repos",
        &render_related(&registry, repo)?,
        true,
    )?;
    if current != expected {
        ensure!(
            mode == "--write",
            "Related repos section is missing or stale"
        );
        write_atomic(&readme_path, expected.as_bytes())?;
    }
    println!("Related repos in sync.");
    Ok(())
}

fn gh(args: &[&str]) -> Option<Value> {
    let out = Command::new("gh")
        .args(args)
        .env("GH_PROMPT_DISABLED", "1")
        .output()
        .ok()?;
    out.status
        .success()
        .then(|| serde_json::from_slice(&out.stdout).ok())
        .flatten()
}

fn gh_file(repo: &str, branch: &str, path: &str) -> Option<String> {
    let url = format!("repos/{repo}/contents/{path}?ref={branch}");
    // Raw media type returns content directly; missing/unauthorized are distinct from an empty file.
    let out = Command::new("gh")
        .args(["api", &url, "-H", "Accept: application/vnd.github.raw+json"])
        .env("GH_PROMPT_DISABLED", "1")
        .output()
        .ok()?;
    out.status
        .success()
        .then(|| String::from_utf8(out.stdout).ok())
        .flatten()
}

fn ci_state(runs: Option<&Value>, workflow: &str, commits: &[&str]) -> &'static str {
    let Some(runs) = runs.and_then(Value::as_array) else {
        return "unknown";
    };
    for sha in commits {
        let matching: Vec<_> = runs
            .iter()
            .filter(|r| field(r, "workflowName") == workflow && field(r, "headSha") == *sha)
            .collect();
        if matching.is_empty() {
            continue;
        }
        if matching.iter().any(|r| field(r, "status") != "completed") {
            return "pending";
        }
        return if matching.iter().all(|r| field(r, "conclusion") == "success") {
            "verified"
        } else {
            "failed"
        };
    }
    "unknown"
}

fn fleet(root: &Path, args: &[String]) -> Result<()> {
    let args = Args::parse(
        args,
        &["--root", "--remote-url"],
        &[
            "--markdown",
            "--json",
            "--fail-on-drift",
            "--offline",
            "--discover",
        ],
    )?;
    ensure!(args.action.is_none(), "Unexpected fleet argument");
    let root = args.root(root);
    let registry = load_siblings(&root)?;
    let latest = latest_version(&root, args.has("--offline"), &remote_url(&args));
    let mut rows = Vec::new();
    for entry in entries(&registry) {
        let repo = field(entry, "repo");
        let branch = field(entry, "branch");
        let workflow = entry["ci_workflow"].as_str().unwrap_or("CI");
        let offline = args.has("--offline");
        let state = if offline {
            None
        } else {
            gh_file(repo, branch, STATUS).and_then(|s| serde_json::from_str::<Value>(&s).ok())
        };
        let repo_info = if offline {
            None
        } else {
            gh(&["api", &format!("repos/{repo}")])
        };
        let lineage = state.as_ref().and_then(lineage);
        let mut status = version_status(lineage.as_ref(), latest.as_deref(), false);
        if state.is_none() && (repo_info.is_none() || entry["relation"] == "derived") {
            status = "unavailable";
        } else if status == "untracked" && entry["relation"] == "adopted" {
            status = "adopted";
        }
        // A pre-v2 derived sibling is waiting for an explicit Rust migration, even if
        // the latest published release is still v1. This is separate from CI failure.
        let rust_config = if offline {
            None
        } else {
            gh_file(repo, branch, "webapp.toml")
        };
        let migration = if rust_config.is_some() {
            "complete"
        } else if lineage
            .as_ref()
            .and_then(|l| semver(field(l, "version")))
            .is_some_and(|v| v.0 < 2)
            || (entry["relation"] == "adopted" && lineage.is_none() && repo_info.is_some())
        {
            "pending"
        } else if state.is_some()
            && lineage
                .as_ref()
                .and_then(|l| semver(field(l, "version")))
                .is_some_and(|v| v.0 >= 2)
        {
            "complete"
        } else {
            "unknown"
        };
        let branch_info = if offline {
            None
        } else {
            gh(&["api", &format!("repos/{repo}/branches/{branch}")])
        };
        let sha = branch_info
            .as_ref()
            .and_then(|v| v["commit"]["sha"].as_str())
            .unwrap_or("");
        let runs = if offline || sha.is_empty() {
            None
        } else {
            gh(&[
                "run",
                "list",
                "--repo",
                repo,
                "--commit",
                sha,
                "--limit",
                "100",
                "--json",
                "workflowName,headSha,status,conclusion,event",
            ])
        };
        let ci = ci_state(runs.as_ref(), workflow, &[sha]);
        let security_gate = ci_state(runs.as_ref(), "Security Scan", &[sha]);
        let release = if offline {
            None
        } else {
            gh(&[
                "release", "list", "--repo", repo, "--limit", "1", "--json", "tagName",
            ])
        };
        let prs = if offline {
            None
        } else {
            gh(&[
                "pr", "list", "--repo", repo, "--state", "open", "--json", "number", "--limit",
                "100",
            ])
        };
        let readme = if offline {
            None
        } else {
            gh_file(repo, branch, "README.md")
        };
        let related = match readme {
            None => "unknown",
            Some(readme) => match marker_span(
                &readme,
                "<!-- related-repos:start -->",
                "<!-- related-repos:end -->",
            ) {
                Ok(None) => "missing",
                Ok(Some(_))
                    if replace_body(
                        &readme,
                        "related-repos",
                        &render_related(&registry, repo)?,
                        false,
                    )? == readme =>
                {
                    "ok"
                }
                _ => "stale",
            },
        };
        rows.push(json!({
            "name": repo.rsplit('/').next().unwrap_or(repo), "repo": repo,
            "relation": entry["relation"], "app_release": release.as_ref().and_then(|v| v[0]["tagName"].as_str()),
            "boilerplate_version": lineage.as_ref().map(|l| &l["version"]),
            "boilerplate_revision": lineage.as_ref().map(|l| &l["revision"]),
            "status": status, "rust_migration": migration, "ci_workflow": workflow, "ci": ci, "security_gate": security_gate,
            "open_prs": prs.as_ref().and_then(Value::as_array).map(Vec::len),
            "main_protected": branch_info.as_ref().and_then(|v| v["protected"].as_bool()),
            "pages": repo_info.as_ref().and_then(|v| v["has_pages"].as_bool()),
            "related_repos": related,
        }));
    }
    let mut result = json!({"latest_boilerplate_version": latest, "repos": rows});
    if args.has("--discover") && !args.has("--offline") {
        let owner = REPO.split('/').next().unwrap_or("LegendaryLionMan");
        let repos = gh(&[
            "repo",
            "list",
            owner,
            "--visibility",
            "public",
            "--limit",
            "100",
            "--json",
            "nameWithOwner,defaultBranchRef",
        ]);
        let mut unregistered = Vec::new();
        for repo in repos
            .as_ref()
            .and_then(Value::as_array)
            .into_iter()
            .flatten()
        {
            let name = field(repo, "nameWithOwner");
            if name.eq_ignore_ascii_case(REPO)
                || entries(&registry)
                    .iter()
                    .any(|e| field(e, "repo").eq_ignore_ascii_case(name))
            {
                continue;
            }
            if let Some(state) = gh_file(name, field(&repo["defaultBranchRef"], "name"), STATUS)
                .and_then(|s| serde_json::from_str::<Value>(&s).ok())
                && lineage(&state).is_some()
            {
                unregistered.push(name.to_owned());
            }
        }
        result["unregistered"] = json!(unregistered);
    }
    if args.has("--json") {
        report(&result)?;
    } else {
        println!(
            "Boilerplate latest release: {}",
            latest.as_deref().unwrap_or("unknown")
        );
        println!(
            "\n| Repository | App release | Boilerplate | Lineage | Rust migration | CI | Security gate | Open PRs | Related repos |"
        );
        println!("| --- | --- | --- | --- | --- | --- | --- | --- | --- |");
        for row in &rows {
            let value = |key| row[key].as_str().unwrap_or("unknown");
            println!(
                "| [{}](https://github.com/{}) | {} | {} | {} | {} | {} | {} | {} | {} |",
                value("name"),
                value("repo"),
                value("app_release"),
                value("boilerplate_version"),
                value("status"),
                value("rust_migration"),
                value("ci"),
                value("security_gate"),
                row["open_prs"]
                    .as_u64()
                    .map(|n| n.to_string())
                    .unwrap_or("unknown".to_owned()),
                value("related_repos")
            );
        }
    }
    if args.has("--fail-on-drift") {
        ensure!(
            rows.iter().all(|row| row["status"] != "unavailable"
                && row["ci"] != "failed"
                && row["security_gate"] != "failed"
                && !matches!(field(row, "related_repos"), "missing" | "stale")
                && !(row["relation"] == "derived"
                    && matches!(
                        field(row, "status"),
                        "untracked" | "unverified" | "partial" | "update-available"
                    ))),
            "Fleet drift detected"
        );
    }
    Ok(())
}

pub fn run(root: &Path, command: &str, args: &[String]) -> Result<()> {
    match command {
        "bootstrap" => bootstrap(root, args),
        "fleet" => fleet(root, args),
        "harness" => harness(root, args),
        "upgrade" => {
            let args = Args::parse(
                args,
                &[
                    "--root",
                    "--remote-url",
                    "--version",
                    "--revision",
                    "--from",
                    "--to",
                    "--branch",
                    "--repo",
                    "--dir",
                ],
                &[
                    "--offline",
                    "--json",
                    "--check",
                    "--plan",
                    "--apply",
                    "--write",
                    "--managed-only",
                ],
            )?;
            let root = args.root(root);
            match args.action.as_deref() {
                Some("version") => version_info(&root, &args),
                Some("adopt") => adopt(&root, &args),
                Some("verify") => verify(&root, &args),
                Some("registry") => registry_command(&root, &args),
                Some("related") => related_command(&root, &args),
                Some(other) => bail!("Unknown upgrade action: {other}"),
                None => upgrade_files(&root, &args),
            }
        }
        _ => Err(anyhow!("Unknown generator command {command}")),
    }
}
