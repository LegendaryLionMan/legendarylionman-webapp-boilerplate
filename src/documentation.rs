use anyhow::{Context, Result, ensure};
use regex::Regex;
use std::{
    fs,
    path::{Component, Path, PathBuf},
};
use walkdir::WalkDir;

const SKIP_DIRS: &[&str] = &[
    ".git",
    ".tmp",
    ".venv",
    "venv",
    ".pytest_cache",
    "__pycache__",
    "target",
    "dist",
    "build",
    "node_modules",
    "qa_screenshots",
];

fn prose(text: &str, inline_code: &Regex) -> String {
    let mut result = String::new();
    let mut fence = None;
    for line in text.lines() {
        let trimmed = line.trim_start();
        let marker = trimmed.as_bytes().first().copied();
        let count = trimmed
            .bytes()
            .take_while(|byte| Some(*byte) == marker)
            .count();
        let delimiter = marker.filter(|byte| matches!(byte, b'`' | b'~') && count >= 3);
        if let Some((opened, width)) = fence {
            if delimiter == Some(opened) && count >= width && trimmed[count..].trim().is_empty() {
                fence = None;
            }
        } else if let Some(marker) = delimiter {
            fence = Some((marker, count));
        } else {
            // Keep the surrounding Markdown structure, including code-formatted link labels.
            result.push_str(&inline_code.replace_all(line, "x"));
        }
        result.push('\n');
    }
    result
}

fn decode_url_path(value: &str) -> Result<String> {
    let mut decoded = Vec::new();
    let mut bytes = value.bytes();
    while let Some(byte) = bytes.next() {
        if byte == b'%' {
            let high = bytes
                .next()
                .and_then(|b| (b as char).to_digit(16))
                .context("Invalid percent escape")?;
            let low = bytes
                .next()
                .and_then(|b| (b as char).to_digit(16))
                .context("Invalid percent escape")?;
            decoded.push((high * 16 + low) as u8);
        } else {
            decoded.push(byte);
        }
    }
    String::from_utf8(decoded).context("Link path is not valid UTF-8")
}

fn external(href: &str) -> bool {
    if href.starts_with(['/', '#']) {
        return true;
    }
    // A drive-qualified filesystem path is not a web URL.
    let drive_path = href.as_bytes().get(1) == Some(&b':')
        && href
            .as_bytes()
            .get(2)
            .is_some_and(|byte| matches!(byte, b'/' | b'\\'));
    !drive_path && url::Url::parse(href).is_ok()
}

fn check_target(root: &Path, doc: &Path, href: &str) -> Result<()> {
    let href = href.trim();
    if href.is_empty() || external(href) {
        return Ok(());
    }
    let file = href.split(['#', '?']).next().unwrap_or_default();
    if file.is_empty() {
        return Ok(());
    }
    let decoded = decode_url_path(file)?.replace('\\', "/");
    let mut relative = doc.parent().unwrap_or_else(|| Path::new("")).to_owned();
    for component in Path::new(&decoded).components() {
        match component {
            Component::Normal(part) => relative.push(part),
            Component::CurDir => {}
            Component::ParentDir => ensure!(relative.pop(), "Link escapes the project"),
            Component::RootDir | Component::Prefix(_) => anyhow::bail!("Link escapes the project"),
        }
    }
    // Reject drive-qualified links even on systems that do not treat them as path prefixes.
    ensure!(
        decoded.as_bytes().get(1) != Some(&b':'),
        "Link escapes the project"
    );
    let target = root.join(&relative);
    let raw_target = root
        .join(doc.parent().unwrap_or_else(|| Path::new("")))
        .join(&decoded);
    // Inspect existing ancestors as well, so a missing file below an external symlink is rejected.
    for ancestor in raw_target
        .ancestors()
        .take_while(|path| path.starts_with(root))
    {
        if ancestor.exists() {
            ensure!(
                ancestor.canonicalize()?.starts_with(root),
                "Link escapes the project"
            );
        }
    }
    let generated = relative.components().next().is_some_and(|component| {
        matches!(component, Component::Normal(name) if name == "dist" || name == ".tmp")
    });
    ensure!(target.exists() || generated, "Missing local target");
    Ok(())
}

fn line_number(text: &str, offset: usize) -> usize {
    text.as_bytes()[..offset]
        .iter()
        .filter(|byte| **byte == b'\n')
        .count()
        + 1
}

fn record_target(errors: &mut Vec<String>, root: &Path, doc: &Path, line: usize, href: &str) {
    if let Err(error) = check_target(root, doc, href) {
        errors.push(format!("{}:{line}: {error}: {href}", doc.display()));
    }
}

pub fn check(root: &Path) -> Result<()> {
    let root = root.canonicalize()?;
    let inline_code = Regex::new(r"`+[^`\n]*`+")?;
    // Accept ordinary and angle-bracket destinations, with an optional quoted title.
    let markdown = Regex::new(
        r#"(?P<image>!)?\[(?P<label>(?:\\.|[^\[\]\n]|\[[^\[\]\n]*\])*)\]\(\s*(?:<(?P<angled>[^>\n]*)>|(?P<href>(?:[^\s()]|\([^()\n]*\))*))(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'))?\s*\)"#,
    )?;
    let reference = Regex::new(r#"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*(?:<([^>\n]+)>|([^\s]+))"#)?;
    let empty_reference_image = Regex::new(r"!\[\s*\]\[[^\]\n]+\]")?;
    let html_tag = Regex::new(r"(?is)<(img|a)\b[^>]*>")?;
    let attribute =
        Regex::new(r#"(?i)([a-z_:][a-z0-9_.:-]*)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))"#)?;
    let mut docs = Vec::<PathBuf>::new();
    for entry in WalkDir::new(&root).into_iter().filter_entry(|entry| {
        entry.depth() == 0
            || !entry.file_type().is_dir()
            || !entry
                .file_name()
                .to_str()
                .is_some_and(|name| SKIP_DIRS.contains(&name))
    }) {
        let entry = entry?;
        if entry.file_type().is_file()
            && entry
                .path()
                .extension()
                .is_some_and(|ext| ext.eq_ignore_ascii_case("md"))
        {
            docs.push(entry.into_path());
        }
    }
    docs.sort();
    let mut errors = Vec::new();
    for path in docs {
        let doc = path.strip_prefix(&root)?;
        if doc == Path::new("CHANGELOG.md") || doc == Path::new("01. Planning/PROJECT-REVIEW.md") {
            continue;
        }
        let text = prose(
            &fs::read_to_string(&path).with_context(|| format!("Reading {}", doc.display()))?,
            &inline_code,
        );
        for found in markdown.captures_iter(&text) {
            let line = line_number(&text, found.get(0).expect("complete match").start());
            let href = found
                .name("angled")
                .or_else(|| found.name("href"))
                .map(|m| m.as_str())
                .unwrap_or_default();
            if found.name("image").is_some() && found["label"].trim().is_empty() {
                errors.push(format!(
                    "{}:{line}: Image is missing alt text: {href}",
                    doc.display()
                ));
            }
            record_target(&mut errors, &root, doc, line, href);
        }
        for found in empty_reference_image.find_iter(&text) {
            let line = line_number(&text, found.start());
            errors.push(format!(
                "{}:{line}: Reference image is missing alt text",
                doc.display()
            ));
        }
        for found in reference.captures_iter(&text) {
            let line = line_number(&text, found.get(0).expect("complete match").start());
            let href = found
                .get(1)
                .or_else(|| found.get(2))
                .expect("reference destination")
                .as_str();
            record_target(&mut errors, &root, doc, line, href);
        }
        for found in html_tag.captures_iter(&text) {
            let line = line_number(&text, found.get(0).expect("complete match").start());
            let image = found[1].eq_ignore_ascii_case("img");
            let mut alt = None;
            let mut href = None;
            for attr in attribute.captures_iter(&found[0]) {
                let key = attr[1].to_ascii_lowercase();
                let value = attr
                    .get(2)
                    .or_else(|| attr.get(3))
                    .or_else(|| attr.get(4))
                    .expect("attribute value")
                    .as_str();
                match key.as_str() {
                    "alt" if image => alt = Some(value),
                    "src" if image => href = Some(value),
                    "href" if !image => href = Some(value),
                    _ => {}
                }
            }
            if image && alt.is_none_or(|value| value.trim().is_empty()) {
                errors.push(format!(
                    "{}:{line}: HTML image is missing alt text: {}",
                    doc.display(),
                    href.unwrap_or_default()
                ));
            }
            if let Some(href) = href {
                record_target(&mut errors, &root, doc, line, href);
            }
        }
    }
    ensure!(
        errors.is_empty(),
        "Documentation validation failed:\n{}",
        errors.join("\n")
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture() -> tempfile::TempDir {
        let temp = tempfile::tempdir().unwrap();
        fs::create_dir(temp.path().join("04. Documentation")).unwrap();
        fs::create_dir(temp.path().join("01. Planning")).unwrap();
        fs::write(temp.path().join("example image.png"), "").unwrap();
        fs::write(temp.path().join("04. Documentation/guide.md"), "").unwrap();
        temp
    }

    #[test]
    fn valid_local_links_external_links_and_examples() {
        let temp = fixture();
        fs::write(
            temp.path().join("04. Documentation/guide.md"),
            concat!(
                "[`Image`](../example%20image.png)\n",
                "![Example](<../example image.png>)\n",
                "<img alt='Example'\n src=\"../example%20image.png\">\n",
                "[External](https://example.com/missing.md) [External route](/#/example)\n",
                "[Anchor](#heading) [Reference][ref]\n",
                "[ref]: <../example image.png>\n",
                "`[inline example](../missing.md)`\n",
                "```markdown\n![](missing.png)\n```\n",
                "~~~\n[missing](missing.md)\n~~~\n",
                "[Generated](../dist/not-built.html)\n",
                "[Local query](../example%20image.png?download=1#anchor)\n",
            ),
        )
        .unwrap();
        fs::write(temp.path().join("CHANGELOG.md"), "[Historical](removed.md)").unwrap();
        fs::write(
            temp.path().join("01. Planning/PROJECT-REVIEW.md"),
            "[Historical](removed.md)",
        )
        .unwrap();
        check(temp.path()).unwrap();
    }

    #[test]
    fn broken_links_missing_alt_and_project_escapes_are_reported() {
        let temp = fixture();
        fs::write(
            temp.path().join("04. Documentation/guide.md"),
            concat!(
                "[Missing](missing.md)\n",
                "![](../example%20image.png)\n",
                "<img src='../example%20image.png' alt=' '>\n",
                "[Escape](../../outside.md)\n",
                "[Encoded escape](%2e%2e/%2e%2e/outside.md)\n",
                "[Bad reference]: missing-reference.md\n",
                "![][Bad reference]\n",
            ),
        )
        .unwrap();
        let message = check(temp.path()).unwrap_err().to_string();
        assert!(message.contains("missing.md"));
        assert!(message.contains(":2: Image is missing alt text"));
        assert!(message.contains(":3: HTML image is missing alt text"));
        assert!(message.contains("missing-reference.md"));
        assert!(message.contains("Reference image is missing alt text"));
        assert_eq!(message.matches("Link escapes the project").count(), 2);
    }

    #[cfg(unix)]
    #[test]
    fn symlink_cannot_escape_the_project() {
        let temp = fixture();
        let outside = tempfile::tempdir().unwrap();
        fs::write(outside.path().join("external.md"), "").unwrap();
        std::os::unix::fs::symlink(outside.path(), temp.path().join("outside")).unwrap();
        fs::write(
            temp.path().join("04. Documentation/guide.md"),
            "[External](../outside/external.md)",
        )
        .unwrap();
        assert!(
            check(temp.path())
                .unwrap_err()
                .to_string()
                .contains("Link escapes the project")
        );
    }
}
