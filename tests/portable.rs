use std::{
    fs,
    io::{BufRead, BufReader},
    process::{Child, Command, Stdio},
};
use tempfile::tempdir;
const CLI: &str = env!("CARGO_BIN_EXE_webapp-starter");
struct Guard(Child);
impl Drop for Guard {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

#[test]
fn independent_static_pages_and_native_server() {
    let root = tempdir().unwrap();
    let outside = tempdir().unwrap();
    let root = root.path();
    fs::create_dir_all(root.join("public/nested")).unwrap();
    fs::write(
        root.join("webapp.toml"),
        "site='public'\npages=['nested/read.html','contact.html']\nformats=['html','native']\n",
    )
    .unwrap();
    fs::write(root.join("project-status.json"), r#"{"slug":"reader"}"#).unwrap();
    fs::write(
        root.join("public/nested/read.html"),
        r#"<link rel="stylesheet" href="../a.css"><main>Article</main>"#,
    )
    .unwrap();
    fs::write(root.join("public/contact.html"), "<main>Contact</main>").unwrap();
    fs::write(root.join("public/a.css"), "main{width:80%}").unwrap();
    let output = Command::new(CLI)
        .args(["build", "--format", "all"])
        .env("PATH", "")
        .current_dir(root)
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert_eq!(
        fs::read_to_string(root.join("dist/reader-standalone.html")).unwrap(),
        "<style>main{width:80%}</style><main>Article</main>"
    );
    assert!(root.join("dist/pages/contact.html").exists());
    let name = format!("reader{}", std::env::consts::EXE_SUFFIX);
    let path = outside.path().join(&name);
    fs::copy(root.join("dist").join(&name), &path).unwrap();
    let mut server = Guard(
        Command::new(path)
            .current_dir(outside.path())
            .args(["--port", "0"])
            .stdout(Stdio::piped())
            .spawn()
            .unwrap(),
    );
    let url = BufReader::new(server.0.stdout.take().unwrap())
        .lines()
        .next()
        .unwrap()
        .unwrap();
    assert!(url.starts_with("http://127.0.0.1:"));
    let client = reqwest::blocking::Client::builder()
        .no_proxy()
        .timeout(std::time::Duration::from_secs(8))
        .build()
        .unwrap();
    let response = client.get(&url).send().unwrap();
    assert_eq!(response.headers()["cache-control"], "no-store");
    assert_eq!(response.headers()["x-content-type-options"], "nosniff");
    assert!(response.text().unwrap().contains("<main>Article</main>"));
    assert_eq!(
        client
            .get(format!("{url}webapp.toml"))
            .send()
            .unwrap()
            .status(),
        404
    );
    assert_eq!(client.post(&url).send().unwrap().status(), 405);
}

#[test]
fn optional_client_absence() {
    let dir = tempdir().unwrap();
    for (name, data) in [
        (
            "webapp.toml",
            "site='public'\npages=['index.html']\nformats=['html']",
        ),
        ("public/index.html", "<main>Static</main>"),
    ] {
        let path = dir.path().join(name);
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(path, data).unwrap();
    }
    for required in [false, true] {
        let mut cmd = Command::new(CLI);
        cmd.current_dir(dir.path()).env("PATH", "").arg("doctor");
        if required {
            cmd.arg("--require-mmx");
        }
        assert_ne!(cmd.output().unwrap().status.success(), required);
    }
}
