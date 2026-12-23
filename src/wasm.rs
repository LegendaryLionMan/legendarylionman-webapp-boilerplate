//! Shared build step for the starter and its native Rust consumers.
//! Requires only std so it can also run in a consumer's build.rs.
use std::{env, fs, io, path::Path, process::Command};

pub fn compile(source: &Path, output: &Path) -> io::Result<Vec<u8>> {
    let compiler = env::var_os("RUSTC").unwrap_or_else(|| "rustc".into());
    let result = Command::new(compiler)
        .args([
            "--edition=2024",
            "--target=wasm32-unknown-unknown",
            "--crate-type=cdylib",
            "-Copt-level=z",
            "-Cpanic=abort",
            "-Cstrip=symbols",
        ])
        .arg(source)
        .arg("-o")
        .arg(output)
        .output()?;
    if !result.status.success() {
        return Err(io::Error::other(format!(
            "{}\nCheck rustup target add wasm32-unknown-unknown",
            String::from_utf8_lossy(&result.stderr)
        )));
    }
    let bytes = fs::read(output)?;
    if !bytes.starts_with(b"\0asm\x01\0\0\0") {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "Invalid WebAssembly module",
        ));
    }
    Ok(bytes)
}

pub fn inject(script: &str, marker: &str, encoded: &str) -> io::Result<String> {
    if marker.is_empty() || script.matches(marker).count() != 1 {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "Expected exactly one WebAssembly marker",
        ));
    }
    Ok(script.replacen(marker, encoded, 1))
}
