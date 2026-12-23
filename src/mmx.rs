//! Optional MiniMax integration. User content never enters a shell command.
use crate::{has, option};
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::{fs, path::Path, process::Command, time::Duration};
pub const MODELS: &str = "text MiniMax-M4 (fast MiniMax-M3.1-Flash)\nimage MiniMax-H3-Image\nvideo MiniMax-H3\nspeech speech-2.8-hd\nasr asr-1.0\nvision MiniMax-VLM\nmusic music-3.0";
fn client() -> Result<Command> {
    if cfg!(windows) {
        let paths = std::env::var_os("PATH").unwrap_or_default();
        for dir in std::env::split_paths(&paths) {
            if dir.join("mmx.exe").is_file() {
                return Ok(Command::new(dir.join("mmx.exe")));
            }
            if let Ok(shim) = fs::read_to_string(dir.join("mmx.cmd")) {
                let re =
                    regex::Regex::new(r#"(?i)"%dp0%\\(node_modules\\[^"]+\.(?:m?js|cjs))"\s+%\*"#)?;
                let script = dir.join(&re.captures(&shim).context("Unrecognized mmx launcher")?[1]);
                ensure!(script.is_file(), "Missing mmx script");
                let mut cmd = Command::new("node");
                cmd.arg(script);
                return Ok(cmd);
            }
        }
        bail!("mmx not installed")
    }
    Ok(Command::new("mmx"))
}
pub fn version() -> Option<String> {
    let output = client().ok()?.arg("--version").output().ok()?;
    if !output.status.success() {
        return None;
    }
    let line = String::from_utf8_lossy(&output.stdout);
    let v = regex::Regex::new(r"\d+\.\d+\.\d+")
        .ok()?
        .find(&line)?
        .as_str();
    (semver::Version::parse(v).ok()? >= semver::Version::new(1, 0, 31)).then(|| v.into())
}
fn api(kind: &str, prompt: &str, out: Option<&str>) -> Result<()> {
    let client = reqwest::blocking::Client::builder()
        .timeout(Duration::from_secs(180))
        .build()?;
    let (target, bytes) = if kind == "music" {
        let endpoint = std::env::var("WEBAPP_STARTER_MUSIC_API_URL")
            .context("Set WEBAPP_STARTER_MUSIC_API_URL for music-3.0")?;
        let url = url::Url::parse(&endpoint)?;
        ensure!(
            url.scheme() == "https" || url.host_str() == Some("127.0.0.1"),
            "Use HTTPS or loopback"
        );
        let bytes = client
            .post(url)
            .json(&json!({"model":"music-3.0","prompt":prompt}))
            .send()?
            .error_for_status()?
            .bytes()?
            .to_vec();
        let name = format!(
            "track-{}.mp3",
            time::OffsetDateTime::now_utc().unix_timestamp_nanos()
        );
        (Path::new(out.unwrap_or("dist")).join(name), bytes)
    } else {
        let key = std::env::var("MINIMAX_API_KEY")
            .context("Set MINIMAX_API_KEY for direct speech synthesis")?;
        let res:Value=client.post("https://api.minimax.io/v1/t2a_v2").bearer_auth(key)
 .json(&json!({"model":"speech-2.8-hd","text":prompt,"stream":false,"voice_setting":{"voice_id":"English_expressive_narrator","speed":1,"vol":1,"pitch":0},"audio_setting":{"format":"mp3","sample_rate":32000,"bitrate":128000,"channel":1}}))
 .send()?.error_for_status()?.json()?;
        let audio = res["data"]["audio"]
            .as_str()
            .context("Missing speech data")?;
        ensure!(
            audio.is_ascii() && audio.len().is_multiple_of(2),
            "Invalid speech data"
        );
        let bytes = (0..audio.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&audio[i..i + 2], 16))
            .collect::<Result<Vec<_>, _>>()?;
        (Path::new(out.unwrap_or("narration.mp3")).to_owned(), bytes)
    };
    ensure!(!bytes.is_empty(), "Empty media response");
    crate::web::write(&target, &bytes)?;
    println!("{}", target.display());
    Ok(())
}
fn quota(value: &mut Value) {
    match value {
        Value::Object(map) => {
            if let Some(ms) = map.get("remains_time").and_then(Value::as_u64) {
                map.insert("remains_seconds".into(), (ms / 1000).into());
            }
            for child in map.values_mut() {
                quota(child);
            }
        }
        Value::Array(a) => a.iter_mut().for_each(quota),
        _ => (),
    }
}
pub fn run(args: &[String]) -> Result<()> {
    let kind = args.first().context("Specify a modality")?.as_str();
    let dry = has(args, "--dry-run");
    let prompt = if let Some(path) = option(args, "--prompt-file") {
        fs::read_to_string(path)?
    } else {
        args.get(1)
            .filter(|a| !a.starts_with('-'))
            .cloned()
            .unwrap_or_default()
    };
    let input = option(args, "--input");
    let out = option(args, "--out");
    ensure!(
        matches!(kind, "quota" | "asr") || !prompt.trim().is_empty(),
        "Use --prompt-file FILE"
    );
    ensure!(
        option(args, "--model").is_none_or(|m| kind == "music" && m == "music-3.0"),
        "Only pinned models are supported"
    );
    if kind == "music" || kind == "speech" && (cfg!(windows) || has(args, "--direct")) {
        if dry {
            println!("POST {kind} (dry run)");
            return Ok(());
        }
        return api(kind, &prompt, out);
    }
    let mut messages = None;
    let mut cmd = match kind {
        "text" => {
            let tmp = tempfile::Builder::new().suffix(".json").tempfile()?;
            serde_json::to_writer(tmp.as_file(), &json!([{"role":"user","content":prompt}]))?;
            let path = tmp.path().to_str().context("Invalid temp path")?.to_owned();
            messages = Some((tmp, path));
            vec![
                "text",
                "chat",
                "--model",
                if has(args, "--fast") {
                    "MiniMax-M3.1-Flash"
                } else {
                    "MiniMax-M4"
                },
                "--messages-file",
                &messages.as_ref().unwrap().1,
                "--output",
                "json",
            ]
        }
        "image" => vec![
            "image",
            "generate",
            "--model",
            "MiniMax-H3-Image",
            "--prompt",
            &prompt,
            "--aspect-ratio",
            "16:9",
            "--area",
            "2K",
            "--output-format",
            "jpg",
            "--out",
            out.unwrap_or("asset.jpg"),
        ],
        "video" => vec![
            "video",
            "generate",
            "--model",
            "MiniMax-H3",
            "--prompt",
            &prompt,
            "--duration",
            "5",
            "--resolution",
            "768P",
            "--ratio",
            "16:9",
            "--download",
            out.unwrap_or("clip.mp4"),
        ],
        "asr" => vec![
            "speech",
            "transcribe",
            "--file",
            input.context("Provide --input")?,
            "--model",
            "asr-1.0",
            "--response-format",
            "verbose_json",
            "--timestamp-level",
            "word",
        ],
        "vision" => vec![
            "vision",
            "describe",
            "--image",
            input.context("Provide --input")?,
            "--prompt",
            &prompt,
        ],
        "speech" => vec![
            "speech",
            "synthesize",
            "--model",
            "speech-2.8-hd",
            "--text",
            &prompt,
            "--voice",
            "English_expressive_narrator",
            "--format",
            "mp3",
            "--out",
            out.unwrap_or("narration.mp3"),
        ],
        "search" => vec!["search", "query", "--q", &prompt],
        "quota" => vec!["quota", "show", "--output", "json", "--quiet"],
        _ => bail!("Unknown modality {kind}"),
    };
    if let Some(path) = input.filter(|_| matches!(kind, "image" | "video")) {
        cmd.extend(["--image", path]);
    }
    if dry {
        println!("{}", serde_json::to_string(&cmd)?);
        return Ok(());
    }
    ensure!(version().is_some(), "Install mmx >= 1.0.31");
    let mut process = client()?;
    process.args(cmd);
    if kind == "quota" {
        let output = process.output()?;
        ensure!(output.status.success(), "Quota lookup failed");
        let mut value: Value = serde_json::from_slice(&output.stdout)?;
        quota(&mut value);
        println!("{value}");
    } else {
        ensure!(process.status()?.success(), "mmx {kind} failed");
    }
    drop(messages);
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn quota_ms() {
        let mut x = json!({"models":[{"remains_time":45001}]});
        quota(&mut x);
        assert_eq!(x["models"][0]["remains_seconds"], 45);
    }
    #[test]
    fn no_live_requests() {
        for k in [
            "text", "image", "video", "speech", "vision", "music", "asr", "quota", "search",
        ] {
            run(&[
                k.into(),
                "ação\n\"%^\"".into(),
                "--dry-run".into(),
                "--input".into(),
                "demo.png".into(),
            ])
            .unwrap();
        }
        assert!(
            run(&[
                "music".into(),
                "demo".into(),
                "--model".into(),
                "music-2.6".into(),
                "--dry-run".into()
            ])
            .is_err()
        );
    }
}
