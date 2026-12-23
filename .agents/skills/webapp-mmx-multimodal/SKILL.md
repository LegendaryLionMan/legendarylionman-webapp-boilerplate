---
name: webapp-mmx-multimodal
description: >-
  Invoke optional MiniMax mmx 1.0.31+ from the Rust client with pinned models,
  shell-safe prompts, Windows direct speech and quota safeguards.
---

# Optional MiniMax integration

All MiniMax requests go through src/mmx.rs. Non-AI projects must build, test and pass doctor without mmx. Live generation sends prompt or media contents to a remote service and may incur charges. Use dry runs for local contract checks.

| Modality | Pinned model |
| --- | --- |
| Text | MiniMax-M4 (MiniMax-M3.1-Flash with --fast) |
| Image | MiniMax-H3-Image |
| Video | MiniMax-H3 |
| Speech | speech-2.8-hd |
| ASR | asr-1.0 |
| Vision | MiniMax-VLM |
| Music | music-3.0 via configured endpoint |

## 1. Preflight

```powershell
cargo run --locked -- doctor --require-mmx
cargo run --locked -- models
cargo run --locked -- mmx quota
```

Quota performs a live lookup. Treat remains_time as milliseconds and use normalized remains_seconds. Check available quota before video batches.

## 2. Dry-run command examples

Save a UTF-8 prompt.txt beside the project. Each dry run validates and previews the argument or API contract without a live generation request.

```powershell
cargo run --locked -- mmx text --prompt-file prompt.txt --dry-run
cargo run --locked -- mmx image --prompt-file prompt.txt --out asset.jpg --dry-run
cargo run --locked -- mmx video --prompt-file prompt.txt --out clip.mp4 --dry-run
cargo run --locked -- mmx speech --prompt-file prompt.txt --out narration.mp3 --dry-run
cargo run --locked -- mmx asr --input narration.mp3 --dry-run
cargo run --locked -- mmx vision --input qa_screenshots/05_desktop_3pane.png --prompt-file prompt.txt --dry-run
cargo run --locked -- mmx music --prompt-file prompt.txt --dry-run
```

Remove --dry-run only when the project authorizes generation. Text uses a temporary JSON messages file and --output json without --quiet. Image uses --aspect-ratio, --out, area 2K and a JPG output. Video uses --duration 5, --resolution 768P, --ratio 16:9 and --download. Image and video can use --input for a reference. ASR requests verbose_json with word-level timestamps. Keep model and flag changes synchronized in the Rust frontend preview.

## 3. Platform and credential safety

Use Command argument lists and UTF-8 prompt files. On Windows the client invokes mmx.exe or the Node script behind the npm launcher, avoiding command interpreter expansion of quotes, percent signs, caret characters and newlines.

Speech uses the direct HTTPS t2a_v2 client on Windows or when --direct is passed. The direct client reads MINIMAX_API_KEY from the environment, validates response audio and writes the MP3. Never log the key. Music uses WEBAPP_STARTER_MUSIC_API_URL over HTTPS or loopback, and supports music-3.0 exclusively. Legacy music models are blocked.

Treat --dry-run output, console transcripts and generated media as potentially sensitive if prompts contain private data. Keep test prompts synthetic and keep all credentials out of Git.
