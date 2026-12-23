use anyhow::{Context, Result, bail, ensure};
use base64::{Engine as _, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};
use tungstenite::{Message, WebSocket, stream::MaybeTlsStream};

struct ChildGuard(std::process::Child);
impl Drop for ChildGuard {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

const TIMEOUT: Duration = Duration::from_secs(15);

fn navegador() -> Result<PathBuf> {
    if let Some(path) = std::env::var_os("CHROME_BIN") {
        let path = PathBuf::from(path);
        ensure!(path.is_file(), "CHROME_BIN inválido: {}", path.display());
        return Ok(path);
    }
    let mut candidates = Vec::new();
    if let Some(path) = std::env::var_os("PATH") {
        for dir in std::env::split_paths(&path) {
            for name in [
                "google-chrome",
                "google-chrome-stable",
                "chromium",
                "chromium-browser",
                "chrome.exe",
                "msedge.exe",
            ] {
                candidates.push(dir.join(name));
            }
        }
    }
    for var in ["ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"] {
        if let Some(dir) = std::env::var_os(var) {
            let dir = PathBuf::from(dir);
            candidates.push(dir.join("Google/Chrome/Application/chrome.exe"));
            candidates.push(dir.join("Microsoft/Edge/Application/msedge.exe"));
        }
    }
    candidates.push(PathBuf::from(
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ));
    let caches = [
        std::env::var_os("PLAYWRIGHT_BROWSERS_PATH").map(PathBuf::from),
        std::env::var_os("LOCALAPPDATA").map(|dir| PathBuf::from(dir).join("ms-playwright")),
        std::env::home_dir().map(|dir| dir.join(".cache/ms-playwright")),
    ];
    for cache in caches.into_iter().flatten() {
        if let Ok(entries) = std::fs::read_dir(cache) {
            let mut entries: Vec<_> = entries.flatten().map(|entry| entry.path()).collect();
            entries.sort();
            entries.reverse();
            for entry in entries {
                for name in [
                    "chrome-win64/chrome.exe",
                    "chrome-win/chrome.exe",
                    "chrome-linux64/chrome",
                    "chrome-linux/chrome",
                ] {
                    candidates.push(entry.join(name));
                }
            }
        }
    }
    candidates
        .into_iter()
        .find(|path| path.is_file())
        .context("Instale Chrome/Chromium ou defina CHROME_BIN com o caminho do executável.")
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Network {
    Offline,

    LocalOnly,
}

pub struct Browser {
    child: ChildGuard,
    _profile: tempfile::TempDir,
    socket: WebSocket<MaybeTlsStream<std::net::TcpStream>>,
    counter: u64,
    pub requests: Vec<String>,
    errors: Vec<String>,
    loaded: bool,
}

impl Browser {
    pub fn new(width: u32, height: u32, theme: &str, network: Network) -> Result<Self> {
        let profile = tempfile::tempdir()?;
        let mut command = Command::new(navegador()?);
        command
            .args([
                "--headless=new",
                "--hide-scrollbars",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-networking",
                "--disable-component-update",
                "--disable-default-apps",
                "--disable-sync",
                "--no-proxy-server",
                "--disable-dev-shm-usage",
                "--remote-debugging-port=0",
                "about:blank",
            ])
            .arg(format!("--user-data-dir={}", profile.path().display()))
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
        let mut child = ChildGuard(command.spawn()?);
        let deadline = Instant::now() + TIMEOUT;
        let port = loop {
            if let Ok(contents) = std::fs::read_to_string(profile.path().join("DevToolsActivePort"))
                && let Some(port) = contents
                    .lines()
                    .next()
                    .and_then(|line| line.parse::<u16>().ok())
            {
                break port;
            }
            ensure!(
                child.0.try_wait()?.is_none(),
                "Chromium terminou antes de abrir o DevTools"
            );
            ensure!(Instant::now() < deadline, "Chromium não abriu o DevTools");
            std::thread::sleep(Duration::from_millis(50));
        };

        let client = reqwest::blocking::Client::builder()
            .no_proxy()
            .timeout(TIMEOUT)
            .build()?;
        // A porta de controlo pode estar pronta antes do primeiro separador.
        let address = loop {
            let targets: Value = client
                .get(format!("http://127.0.0.1:{port}/json/list"))
                .send()?
                .error_for_status()?
                .json()?;
            if let Some(url) = targets
                .as_array()
                .context("Lista de páginas inválida")?
                .iter()
                .find(|target| target["type"] == "page")
                .and_then(|target| target["webSocketDebuggerUrl"].as_str())
            {
                break url.to_owned();
            }
            ensure!(Instant::now() < deadline, "Página de Chromium em falta");
            std::thread::sleep(Duration::from_millis(50));
        };
        let (mut socket, _) = tungstenite::connect(address.as_str())?;
        if let MaybeTlsStream::Plain(stream) = socket.get_mut() {
            stream.set_read_timeout(Some(TIMEOUT))?;
            stream.set_write_timeout(Some(TIMEOUT))?;
        }
        let mut browser = Self {
            child,
            _profile: profile,
            socket,
            counter: 0,
            requests: Vec::new(),
            errors: Vec::new(),
            loaded: false,
        };
        browser.call("Page.enable", json!({}))?;
        browser.call("Runtime.enable", json!({}))?;
        browser.call("Network.enable", json!({}))?;
        browser.call(
            "Emulation.setDeviceMetricsOverride",
            json!({
                "width": width, "height": height, "deviceScaleFactor": 1, "mobile": false
            }),
        )?;
        browser.call(
            "Emulation.setEmulatedMedia",
            json!({"features": [
                {"name": "prefers-color-scheme", "value": theme},
                {"name": "prefers-reduced-motion", "value": "reduce"}
            ]}),
        )?;
        if network == Network::Offline {
            browser.call(
                "Network.emulateNetworkConditions",
                json!({
                    "offline": true, "latency": 0, "downloadThroughput": 0, "uploadThroughput": 0
                }),
            )?;
        } else {
            // Cumpre apenas a resposta de imagem de teste; todos os pedidos externos falham.
            browser.call(
                "Fetch.enable",
                json!({"patterns": [
                    {"urlPattern": "http://*"}, {"urlPattern": "https://*"}
                ]}),
            )?;
        }
        Ok(browser)
    }

    fn send(&mut self, method: &str, params: Value) -> Result<u64> {
        self.counter += 1;
        self.socket.send(Message::Text(
            json!({
                "id": self.counter, "method": method, "params": params
            })
            .to_string()
            .into(),
        ))?;
        Ok(self.counter)
    }

    fn read(&mut self) -> Result<Value> {
        loop {
            let frame = self.socket.read()?;
            if let Message::Text(frame) = frame {
                let event: Value = serde_json::from_str(&frame)?;
                match event["method"].as_str() {
                    Some("Page.loadEventFired") => self.loaded = true,
                    Some("Runtime.exceptionThrown") => self
                        .errors
                        .push(event["params"]["exceptionDetails"].to_string()),
                    Some("Network.requestWillBeSent") => {
                        if let Some(url) = event["params"]["request"]["url"].as_str() {
                            self.requests.push(url.to_owned());
                        }
                    }
                    Some("Fetch.requestPaused") => {
                        let params = &event["params"];
                        let url = url::Url::parse(
                            params["request"]["url"]
                                .as_str()
                                .context("Pedido sem endereço")?,
                        )?;
                        let id = &params["requestId"];
                        if url.scheme() == "http" && url.host_str() == Some("127.0.0.1") {
                            self.send("Fetch.continueRequest", json!({"requestId":id}))?;
                        } else {
                            self.send(
                                "Fetch.failRequest",
                                json!({"requestId":id,"errorReason":"BlockedByClient"}),
                            )?;
                        }
                    }
                    _ => {}
                }
                return Ok(event);
            }
        }
    }

    pub fn call(&mut self, method: &str, params: Value) -> Result<Value> {
        let id = self.send(method, params)?;
        let deadline = Instant::now() + TIMEOUT;
        loop {
            let event = self.read().with_context(|| format!("DevTools: {method}"))?;
            if event["id"] == id {
                ensure!(
                    event["error"].is_null(),
                    "DevTools {method}: {}",
                    event["error"]
                );
                return Ok(event["result"].clone());
            }
            ensure!(
                Instant::now() < deadline,
                "DevTools {method}: tempo excedido"
            );
        }
    }

    pub fn eval(&mut self, expression: &str) -> Result<Value> {
        let value = self.call(
            "Runtime.evaluate",
            json!({
                "expression": expression, "returnByValue": true, "awaitPromise": true
            }),
        )?;
        ensure!(
            value["exceptionDetails"].is_null(),
            "JavaScript: {} ({expression})",
            value["exceptionDetails"]
        );
        Ok(value["result"]["value"].clone())
    }

    pub fn check(&mut self, expression: &str) -> Result<()> {
        let value = self.eval(expression)?;
        ensure!(value == true, "Verificação falhou: {expression} = {value}");
        Ok(())
    }

    pub fn until(&mut self, expression: &str) -> Result<()> {
        let deadline = Instant::now() + TIMEOUT;
        loop {
            if self.eval(expression)? == true {
                return Ok(());
            }
            if Instant::now() >= deadline {
                bail!("Tempo excedido: {expression}");
            }
            std::thread::sleep(Duration::from_millis(30));
        }
    }

    fn wait_load(&mut self) -> Result<()> {
        let deadline = Instant::now() + TIMEOUT;
        while !self.loaded {
            self.read()?;
            ensure!(Instant::now() < deadline, "Página não carregou");
        }
        Ok(())
    }

    pub fn open(&mut self, address: &str) -> Result<()> {
        self.loaded = false;
        let result = self.call("Page.navigate", json!({"url": address}))?;
        ensure!(
            result["errorText"].is_null(),
            "Navegação: {}",
            result["errorText"]
        );
        self.wait_load()
    }

    pub fn reload(&mut self) -> Result<()> {
        self.loaded = false;
        self.call("Page.reload", json!({}))?;
        self.wait_load()
    }

    pub fn click(&mut self, element: &str) -> Result<()> {
        let point = self.eval(&format!(r#"(() => {{
            const el = {element};
            const point = () => {{
                const b = el.getBoundingClientRect();
                const x = b.left + b.width / 2, y = b.top + b.height / 2;
                return b.width && b.height && el.contains(document.elementFromPoint(x,y)) ? {{x,y}} : null;
            }};
            const current = point();
            if (current) return current;
            el.scrollIntoView({{block:"center",inline:"center"}});
            const scrolled = point();
            if (!scrolled) throw Error("Alvo não visível: " + el.outerHTML);
            return scrolled;
        }})()"#))?;
        for event in ["mouseMoved", "mousePressed", "mouseReleased"] {
            let mut params = point.clone();
            params["type"] = event.into();
            if event != "mouseMoved" {
                params["button"] = "left".into();
                params["clickCount"] = 1.into();
            }
            self.call("Input.dispatchMouseEvent", params)?;
        }
        Ok(())
    }

    pub fn key(&mut self, key: &str, code: u32) -> Result<()> {
        for event in ["keyDown", "keyUp"] {
            let mut params = json!({
                "type": event, "key": key, "code": key, "windowsVirtualKeyCode": code,
                "nativeVirtualKeyCode": code
            });
            if event == "keyDown" && key == "Enter" {
                params["text"] = "\r".into();
                params["unmodifiedText"] = "\r".into();
            }
            self.call("Input.dispatchKeyEvent", params)?;
        }
        Ok(())
    }

    pub fn screenshot(&mut self, destination: &Path) -> Result<()> {
        self.call(
            "Input.dispatchMouseEvent",
            json!({"type":"mouseMoved","x":0,"y":0}),
        )?;
        let screenshot = self.call(
            "Page.captureScreenshot",
            json!({"format":"png","fromSurface":true,"captureBeyondViewport":false}),
        )?;
        std::fs::write(
            destination,
            STANDARD.decode(screenshot["data"].as_str().context("Captura sem dados")?)?,
        )?;
        Ok(())
    }

    pub fn clean(&mut self) -> Result<()> {
        self.eval("true")?;
        ensure!(
            self.errors.is_empty(),
            "Erros JavaScript: {:?}",
            self.errors
        );
        Ok(())
    }
}

impl Drop for Browser {
    fn drop(&mut self) {
        let _ = self.send("Browser.close", json!({}));
        let deadline = Instant::now() + Duration::from_secs(2);
        while Instant::now() < deadline {
            if self.child.0.try_wait().ok().flatten().is_some() {
                break;
            }
            std::thread::sleep(Duration::from_millis(20));
        }
    }
}
