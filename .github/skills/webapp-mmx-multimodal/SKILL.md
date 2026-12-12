---
name: webapp-mmx-multimodal
description: >-
  Invoke optional MiniMax mmx 1.0.31+ multimodality across MiniMax-M4 (text),
  MiniMax-H3-Image (image), MiniMax-H3 (video), speech-2.8-hd (TTS + direct t2a_v2),
  asr-1.0 (ASR), MiniMax-VLM (vision), and music-3.0 (blocking <= music-2.6) with
  Windows CLI safeguards and quota preflight. Use only when a project opts into
  MiniMax AI features.
---

# Optional MiniMax `mmx 1.0.31+` Multimodal Guide

MiniMax is **strictly optional** — non-AI web apps run, bundle, test, and pass `cli doctor` without `mmx` installed. Whenever a project opts into MiniMax, route ALL calls through `src/webapp_starter/mmx.py`:

## 1. Pinned Latest Models (`LATEST_MODELS`)

| Modality | Default Model | Fallback / Policy |
| :--- | :--- | :--- |
| **Text &amp; Reasoning** | `MiniMax-M4` | `MiniMax-M3.1-Flash` fast option |
| **Image Generation** | `MiniMax-H3-Image` | `image-01` fallback (1–16 `--image` refs on H3-Image) |
| **Video Generation** | `MiniMax-H3` | `MiniMax-Hailuo-2.3` legacy |
| **Speech (TTS)** | `speech-2.8-hd` | `speech-2.8-turbo` option |
| **ASR / Alignment** | `asr-1.0` | Word-level `verbose_json` timestamps |
| **Visual QA** | `MiniMax-VLM` | `mmx vision describe` |
| **Music** | `music-3.0` | Open-weights `MiniMax-Music3` via `WEBAPP_STARTER_MUSIC_API_URL`; **blocks `music-2.6` and older** |

## 2. Mandatory CLI & Windows Safeguards

1. **`mmx text chat`**: **NEVER** combine `--quiet` with `--output json` (thinking-only responses print empty stdout). For long JSON prompts with quotes/braces, pass `use_messages_file=True` (writes temp JSON under `%TEMP%` with a bare native path).
2. **`mmx image generate`**: Always use `--aspect-ratio` (never `--aspect`) and `--out` / `--out-dir` (never `--output`). Use `--area 2K --output-format jpg` and `--image <ref>` for visual consistency.
3. **`mmx video generate`**: Pass `--model MiniMax-H3 --duration 5 --resolution 768P --ratio 16:9`. Always check `quota_show()` before batching video clips.
4. **Prompts with quotes, line breaks or Unicode**: never build a shell string. Use `python -m webapp_starter.cli mmx <modality> --prompt-file prompt.txt` (UTF-8; `--dry-run` prints the argv without spending credits), or call the `mmx.py` functions, which pass argument lists. On Windows `default_run` starts the Node script behind npm's `mmx.cmd` shim directly (`mmx.direct_launch`), because `cmd.exe` cuts arguments at line breaks and rewrites `%`, `"` and `^`.
5. **Speech TTS on Windows**: `mmx speech synthesize` can return truncated audio on Windows. Prefer `speech_synthesize_direct()` (direct HTTPS POST to `https://api.minimax.io/v1/t2a_v2`) when exact `voice_modify.intensity` or guaranteed full-length MP3 bytes are required.
6. **Quota Normalization**: `mmx quota show --output json --quiet` reports `remains_time` in **milliseconds** (`// 1000` for seconds).
7. **Music Policy**: `mmx music` was retired in upstream `mmx-cli >= 1.0.28`; configure `WEBAPP_STARTER_MUSIC_API_URL` and never bypass `validate_music_model()`.

## 3. Preflight Check

Before running any MiniMax generation batch:

```powershell
python -m webapp_starter.cli doctor --require-mmx
python -m webapp_starter.cli models
```
