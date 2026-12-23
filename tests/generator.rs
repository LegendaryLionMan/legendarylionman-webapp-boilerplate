#[path = "../src/generator.rs"]
mod generator;

use serde_json::{Value, json};
use std::fs;
use std::path::Path;
use std::process::Command;

fn write(path: &Path, relative: &str, data: &str) {
    let path = path.join(relative);
    fs::create_dir_all(path.parent().unwrap()).unwrap();
    fs::write(path, data).unwrap();
}

fn call(root: &Path, command: &str, args: &[&str]) -> anyhow::Result<()> {
    generator::run(
        root,
        command,
        &args.iter().map(|arg| arg.to_string()).collect::<Vec<_>>(),
    )
}

fn git(root: &Path, args: &[&str]) -> String {
    let out = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(args)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "git {args:?}: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8(out.stdout).unwrap().trim().to_owned()
}

fn commit(root: &Path, message: &str) -> String {
    git(root, &["add", "."]);
    git(
        root,
        &[
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            message,
        ],
    );
    git(root, &["rev-parse", "HEAD"])
}

fn template(root: &Path) {
    write(
        root,
        "project-status.json",
        &json!({"kind":"template", "name":"WebApp Starter", "slug":"webapp-starter"}).to_string(),
    );
    write(root, "tools/branding.json", r#"{"version":"2.0.0"}"#);
    write(
        root,
        "tools/boilerplate-manifest.json",
        &json!({
            "managed":["src/managed.rs"], "merge":["src/merge.rs"],
            "project_owned":["site/**","Cargo.toml","tools/branding.json","project-status.json"],
        })
        .to_string(),
    );
    write(
        root,
        "site/index.html",
        r#"<html data-mmx-enabled="true"><title>WebApp Starter</title></html>"#,
    );
    write(
        root,
        "site/manifest.webmanifest",
        r#"{"name":"WebApp Starter","short_name":"Starter"}"#,
    );
    write(root, "site/sw.js", "const APP = 'webapp-starter';\n");
    write(
        root,
        "Cargo.toml",
        "[package]\nname = \"webapp-starter\"\nversion = \"2.0.0\"\n",
    );
    write(
        root,
        "Cargo.lock",
        "[[package]]\nname = \"webapp-starter\"\nversion = \"2.0.0\"\n",
    );
    write(root, "webapp.toml", "layout = \"studio\"\n");
    write(root, "src/managed.rs", "base\n");
    write(root, "src/merge.rs", "first\n2\n3\n4\n5\n6\n7\n8\nlast\n");
}

fn status(root: &Path) -> Value {
    serde_json::from_slice(&fs::read(root.join("project-status.json")).unwrap()).unwrap()
}

#[test]
fn bootstrap_preview_creation_collision_and_modes() {
    let workspace = tempfile::tempdir().unwrap();
    let source = workspace.path().join("source");
    template(&source);
    let destination = workspace.path().join("project");
    let dest = destination.to_str().unwrap();
    let arguments = [
        "--name",
        "Léo's \"Studio\"",
        "--slug",
        "new-studio",
        "--dest",
        dest,
        "--without-mmx",
    ];
    let mut preview = arguments.to_vec();
    preview.push("--dry-run");
    call(&source, "bootstrap", &preview).unwrap();
    assert!(!destination.exists());
    assert_eq!(status(&source)["kind"], "template");

    call(&source, "bootstrap", &arguments).unwrap();
    assert_eq!(status(&destination)["name"], "Léo's \"Studio\"");
    assert_eq!(
        status(&destination)["github"]["repository"],
        "LegendaryLionMan/new-studio"
    );
    assert_eq!(status(&destination)["boilerplate"]["verified"], false);
    assert!(
        fs::read_to_string(destination.join("site/index.html"))
            .unwrap()
            .contains("data-mmx-enabled=\"false\"")
    );
    assert!(
        fs::read_to_string(destination.join("Cargo.toml"))
            .unwrap()
            .contains("name = \"webapp-starter\"")
    );
    assert!(
        fs::read_to_string(destination.join("Cargo.lock"))
            .unwrap()
            .contains("version = \"0.1.0\"")
    );
    assert_eq!(
        git(&destination, &["remote", "get-url", "origin"]),
        "https://github.com/LegendaryLionMan/new-studio.git"
    );
    assert!(call(&source, "bootstrap", &arguments).is_err());
    assert!(
        call(
            &destination,
            "bootstrap",
            &["--name", "Again", "--slug", "again"]
        )
        .is_err()
    );
    assert!(
        call(
            &source,
            "bootstrap",
            &["--name", "Bad", "--slug", "bad--slug"]
        )
        .is_err()
    );
    call(
        &source,
        "bootstrap",
        &["--name", "AI Studio", "--slug", "ai-studio"],
    )
    .unwrap();
    assert!(
        fs::read_to_string(source.join("site/index.html"))
            .unwrap()
            .contains("data-mmx-enabled=\"true\"")
    );
}

#[test]
fn offline_upgrade_preserves_project_content_and_detects_conflicts_before_writing() {
    let workspace = tempfile::tempdir().unwrap();
    let source = workspace.path().join("upstream");
    template(&source);
    git(&source, &["init", "-b", "main"]);
    let base = commit(&source, "base");
    git(&source, &["tag", "v2.0.0"]);
    let destination = workspace.path().join("project");
    call(
        &source,
        "bootstrap",
        &[
            "--name",
            "App",
            "--slug",
            "test-app",
            "--dest",
            destination.to_str().unwrap(),
            "--upstream-revision",
            &base,
        ],
    )
    .unwrap();
    assert_eq!(status(&destination)["boilerplate"]["verified"], true);
    write(
        &destination,
        "src/merge.rs",
        "custom first\n2\n3\n4\n5\n6\n7\n8\nlast\n",
    );
    write(&destination, "site/index.html", "project page\n");
    commit(&destination, "project customizations");

    write(&source, "src/managed.rs", "upstream fix\n");
    write(
        &source,
        "src/merge.rs",
        "first\n2\n3\n4\n5\n6\n7\n8\nupstream last\n",
    );
    write(&source, "site/index.html", "upstream page\n");
    write(&source, "tools/branding.json", r#"{"version":"2.1.0"}"#);
    let target = commit(&source, "fix");
    git(&source, &["tag", "v2.1.0"]);
    let remote = source.to_str().unwrap();
    call(
        &destination,
        "upgrade",
        &[
            "--plan",
            "--offline",
            "--remote-url",
            remote,
            "--to",
            "2.1.0",
        ],
    )
    .unwrap();
    assert_eq!(
        fs::read_to_string(destination.join("src/managed.rs")).unwrap(),
        "base\n"
    );
    call(
        &destination,
        "upgrade",
        &[
            "--apply",
            "--managed-only",
            "--offline",
            "--remote-url",
            remote,
            "--to",
            "2.1.0",
        ],
    )
    .unwrap();
    assert_eq!(status(&destination)["boilerplate"]["revision"], base);
    assert_eq!(
        status(&destination)["boilerplate"]["pending"]["paths"],
        json!(["src/merge.rs"])
    );
    assert_eq!(
        fs::read_to_string(destination.join("src/merge.rs")).unwrap(),
        "custom first\n2\n3\n4\n5\n6\n7\n8\nlast\n"
    );
    commit(&destination, "apply managed files");
    call(
        &destination,
        "upgrade",
        &[
            "--apply",
            "--offline",
            "--remote-url",
            remote,
            "--to",
            "2.1.0",
        ],
    )
    .unwrap();
    assert_eq!(
        fs::read_to_string(destination.join("src/merge.rs")).unwrap(),
        "custom first\n2\n3\n4\n5\n6\n7\n8\nupstream last\n"
    );
    assert_eq!(
        fs::read_to_string(destination.join("site/index.html")).unwrap(),
        "project page\n"
    );
    assert_eq!(status(&destination)["boilerplate"]["revision"], target);
    assert!(status(&destination)["boilerplate"]["pending"].is_null());
    write(&destination, "src/managed.rs", "local edit\n");
    commit(&destination, "customize managed");

    write(&source, "src/managed.rs", "incompatible upstream fix\n");
    write(
        &source,
        "src/merge.rs",
        "first\n2\n3\n4\n5\n6\n7\n8\nsecond upstream last\n",
    );
    write(&source, "tools/branding.json", r#"{"version":"2.2.0"}"#);
    commit(&source, "conflict");
    git(&source, &["tag", "v2.2.0"]);
    let before = status(&destination);
    let branch = git(&destination, &["branch", "--show-current"]);
    assert!(
        call(
            &destination,
            "upgrade",
            &[
                "--apply",
                "--offline",
                "--remote-url",
                remote,
                "--to",
                "2.2.0"
            ]
        )
        .is_err()
    );
    assert_eq!(status(&destination), before);
    assert_eq!(git(&destination, &["branch", "--show-current"]), branch);
    assert_eq!(git(&destination, &["status", "--porcelain"]), "");
}

#[test]
fn harness_install_is_idempotent_and_preserves_bytes() {
    let workspace = tempfile::tempdir().unwrap();
    let root = workspace.path();
    let source = root.join("source");
    let home = root.join("home");
    write(&source, "04. Documentation/HARNESS-RULES.md", "Rules\n");
    let original = "\u{feff}Local instructions\r\n";
    write(&home, ".codex/AGENTS.md", original);
    let home = home.to_str().unwrap();
    call(&source, "harness", &["--home", home]).unwrap();
    call(&source, "harness", &["--home", home, "--check"]).unwrap();
    let path = Path::new(home).join(".codex/AGENTS.md");
    let content = fs::read_to_string(&path).unwrap();
    assert!(content.starts_with(original));
    call(&source, "harness", &["--home", home, "--uninstall"]).unwrap();
    assert_eq!(fs::read_to_string(path).unwrap(), original);
}
