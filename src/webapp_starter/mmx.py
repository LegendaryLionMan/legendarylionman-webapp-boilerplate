"""Optional unified MiniMax ``mmx`` (1.0.31+) multimodal client for WebApp Starter.

MiniMax usage is strictly **optional** — non-AI web apps never need ``mmx`` installed.
When multimodal generation IS used, route all calls through this module so latest
models, Windows CLI caveats, transport retries, and secret masking are enforced:

  - text     -> ``MiniMax-M4`` (with ``MiniMax-M3.1-Flash`` fast fallback)
  - image    -> ``MiniMax-H3-Image`` (with ``--image`` 1-16 refs & ``--area``)
  - video    -> ``MiniMax-H3`` (4-15s, 768P/2K, first/last/reference frames)
  - speech   -> ``speech-2.8-hd`` (``speech-2.8-turbo`` option + direct ``t2a_v2`` helper)
  - asr      -> ``asr-1.0`` (sentence/word timestamps)
  - vision   -> ``MiniMax-VLM`` (via ``mmx vision describe``)
  - search   -> MiniMax Web Search (via ``mmx search query``)
  - music    -> ``music-3.0`` (MiniMax-Music3 HTTP endpoint; blocks <= music-2.6)
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

_log = logging.getLogger("webapp_starter.mmx")

LATEST_MODELS: dict[str, str] = {
    "text": "MiniMax-M4",
    "text_fast": "MiniMax-M3.1-Flash",
    "image": "MiniMax-H3-Image",
    "image_legacy": "image-01",
    "video": "MiniMax-H3",
    "video_legacy": "MiniMax-Hailuo-2.3",
    "speech": "speech-2.8-hd",
    "speech_turbo": "speech-2.8-turbo",
    "asr": "asr-1.0",
    "vision": "MiniMax-VLM",
    "music": "music-3.0",
}

ALLOWED_MUSIC_MODELS: frozenset[str] = frozenset({"music-3.0", "MiniMax-Music3"})
BLOCKED_MUSIC_MODELS: frozenset[str] = frozenset({
    "music-2.6", "music-2.6-free", "music-2.5", "music-2.5+",
    "music-2.0", "music-1.5", "music-1.0",
})

SUPPORTED_MODALITIES: tuple[str, ...] = (
    "text.chat",
    "image.generate",
    "video.generate",
    "speech.synthesize",
    "speech.transcribe",
    "vision.describe",
    "search.query",
    "music.generate",
)

MMX_RETRY_RC = 6
MMX_RETRY_DELAY_SEC = 20.0
MINIMAX_T2A_URL = "https://api.minimax.io/v1/t2a_v2"
_OUTPUT_EXTENSIONS = (
    ".mp3", ".wav", ".flac", ".opus", ".aac",
    ".jpg", ".jpeg", ".png", ".webp",
    ".mp4", ".mov", ".webm",
    ".srt", ".vtt", ".json",
)


@dataclass
class InvokeResult:
    """Outcome of a single mmx or multimodal API invocation."""

    action: str
    args: list[str]
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    output_path: Optional[str] = None
    elapsed_sec: float = 0.0
    retried: bool = False
    model: Optional[str] = None
    payload: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.exit_code == 0


def resolve_mmx_cmd() -> str:
    """Resolve the ``mmx`` CLI path portably across Windows/macOS/Linux."""
    override = os.environ.get("WEBAPP_STARTER_MMX_CMD")
    if override:
        return override
    for cand in ("mmx.cmd", "mmx"):
        found = shutil.which(cand)
        if found:
            return found
    npm_win = Path.home() / "AppData" / "Roaming" / "npm" / "mmx.cmd"
    if npm_win.exists():
        return str(npm_win)
    return "mmx"


_NPM_SHIM_SCRIPT_RE = re.compile(r'"%dp0%\\(?P<script>node_modules\\[^"]+\.(?:m?js|cjs))"\s+%\*', re.IGNORECASE)


def direct_launch(cmd: str) -> list[str]:
    """The argv prefix that runs ``cmd`` without ``cmd.exe`` re-parsing the arguments.

    On Windows, npm installs ``mmx`` as a ``mmx.cmd`` shim. Running a ``.cmd`` file goes
    through ``cmd.exe``, which cuts arguments at line breaks and rewrites ``%``, ``"`` and
    ``^`` - a prompt with any of them reaches MiniMax changed. For a standard npm shim the
    Node script it wraps is started directly instead; anything else is returned unchanged.
    """
    path = Path(cmd)
    if os.name != "nt" or path.suffix.lower() not in (".cmd", ".bat") or not path.is_file():
        return [cmd]
    try:
        match = _NPM_SHIM_SCRIPT_RE.search(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return [cmd]
    if not match:
        return [cmd]
    script = path.parent / match.group("script").replace("\\", os.sep)
    node = path.parent / "node.exe"
    node_cmd = str(node) if node.is_file() else shutil.which("node")
    if not script.is_file() or not node_cmd:
        return [cmd]
    return [node_cmd, str(script)]


def is_mmx_available() -> bool:
    """Return True if an executable ``mmx`` binary can be located."""
    cmd = resolve_mmx_cmd()
    return bool(shutil.which(cmd) or Path(cmd).is_file())


def mmx_env() -> dict[str, str]:
    """Return subprocess environment with MMX_CONFIG_DIR resolved safely."""
    env = os.environ.copy()
    if "MMX_CONFIG_DIR" not in env:
        mmx_dir = Path.home() / ".mmx"
        if mmx_dir.is_dir():
            env["MMX_CONFIG_DIR"] = str(mmx_dir)
    return env


def resolve_api_key() -> Optional[str]:
    """Resolve MiniMax API key from MINIMAX_API_KEY or user-local ~/.mmx/config.json."""
    key = os.environ.get("MINIMAX_API_KEY", "").strip()
    if key:
        return key
    config_dir = Path(os.environ.get("MMX_CONFIG_DIR") or (Path.home() / ".mmx"))
    for fname in ("config.json", "credentials.json"):
        cfg_path = config_dir / fname
        if cfg_path.is_file():
            try:
                data = json.loads(cfg_path.read_text(encoding="utf-8"))
                for field_name in ("apiKey", "api_key", "key", "token"):
                    val = data.get(field_name)
                    if isinstance(val, str) and val.strip():
                        return val.strip()
            except (OSError, json.JSONDecodeError):
                continue
    return None


def _norm_path(path: Path | str) -> str:
    """Normalize filesystem path for mmx CLI flags (native separators)."""
    return str(Path(path))


_ABS_PATH_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|/|\\\\)")


def extract_output_path(
    stdout: str,
    output_dir: Optional[Path] = None,
    *,
    newer_than: Optional[float] = None,
) -> Optional[str]:
    """Parse an output file path from mmx stdout, else the newest file in ``output_dir``.

    The fallback only considers files modified at or after ``newer_than`` (a ``time.time()``
    value taken before the call), so a failed call never reports an older file as its output.
    """
    candidates: list[Path] = []
    for raw in stdout.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("{") and line.endswith("}"):
            try:
                obj = json.loads(line)
                for key in ("path", "file", "saved", "out", "output_path"):
                    val = obj.get(key)
                    if isinstance(val, str) and val:
                        candidates.append(Path(val))
            except json.JSONDecodeError:
                pass
        bare = line.strip('"').strip("'")
        if _ABS_PATH_RE.match(bare):
            # A bare absolute path ("C:\\out\\a.png", "/tmp/a.png"): keep the drive letter.
            if any(bare.lower().endswith(ext) for ext in _OUTPUT_EXTENSIONS):
                candidates.append(Path(bare))
        elif ":" in line:
            tail = line.split(":", 1)[1].strip().strip('"').strip("'")
            if any(tail.lower().endswith(ext) for ext in _OUTPUT_EXTENSIONS):
                candidates.append(Path(tail))
    if candidates:
        return str(candidates[-1])
    if output_dir is not None:
        try:
            files = sorted(
                (
                    p for p in Path(output_dir).glob("*")
                    if p.is_file() and (newer_than is None or p.stat().st_mtime >= newer_than - 1.0)
                ),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            if files:
                return str(files[0])
        except OSError:
            pass
    return None


def default_run(args: Sequence[str], *, timeout: int = 180, model: Optional[str] = None) -> InvokeResult:
    """Execute an mmx CLI command via subprocess.run."""
    arg_list = [str(a) for a in args]
    action = " ".join(arg_list[1:3]) if len(arg_list) > 2 else "mmx"
    start = time.monotonic()
    launch = [*direct_launch(arg_list[0]), *arg_list[1:]] if arg_list else arg_list
    try:
        proc = subprocess.run(
            launch,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=mmx_env(),
        )
        return InvokeResult(
            action=action,
            args=arg_list,
            exit_code=proc.returncode,
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            elapsed_sec=time.monotonic() - start,
            model=model,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - start
        return InvokeResult(
            action=action,
            args=arg_list,
            exit_code=124,
            stderr=f"TIMEOUT after {elapsed:.1f}s: {exc}",
            elapsed_sec=elapsed,
            model=model,
        )
    except Exception as exc:
        return InvokeResult(
            action=action,
            args=arg_list,
            exit_code=1,
            stderr=f"{type(exc).__name__}: {exc}",
            elapsed_sec=time.monotonic() - start,
            model=model,
        )


def _run_with_retry(
    args: Sequence[str],
    *,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
    retry_on_transport_error: bool = True,
    retry_delay_sec: float = MMX_RETRY_DELAY_SEC,
    model: Optional[str] = None,
    output_dir: Optional[Path] = None,
) -> InvokeResult:
    exec_fn = runner or (lambda cmd: default_run(cmd, model=model))
    started = time.time()
    res = exec_fn(args)
    if res.model is None:
        res.model = model
    if res.output_path is None and res.ok:
        res.output_path = extract_output_path(res.stdout, output_dir, newer_than=started)
    if not res.ok and res.exit_code == MMX_RETRY_RC and retry_on_transport_error:
        _log.info("mmx returned rc=%s; retrying after %.1fs", res.exit_code, retry_delay_sec)
        time.sleep(retry_delay_sec)
        started = time.time()
        res = exec_fn(args)
        res.retried = True
        if res.model is None:
            res.model = model
        if res.output_path is None and res.ok:
            res.output_path = extract_output_path(res.stdout, output_dir, newer_than=started)
    return res


def validate_music_model(model: Optional[str]) -> str:
    """Enforce the music-3.0 policy (block music-2.6/2.5 and earlier)."""
    chosen = (model or LATEST_MODELS["music"]).strip()
    if chosen in BLOCKED_MUSIC_MODELS:
        raise ValueError(
            f"Blocked music model {chosen!r}; only {sorted(ALLOWED_MUSIC_MODELS)} are allowed"
        )
    if chosen not in ALLOWED_MUSIC_MODELS:
        raise ValueError(
            f"Unsupported music model {chosen!r}; expected one of {sorted(ALLOWED_MUSIC_MODELS)}"
        )
    return chosen


def text_chat(
    prompt: str,
    *,
    system: Optional[str] = None,
    model: str = LATEST_MODELS["text"],
    max_tokens: int = 4096,
    temperature: Optional[float] = None,
    output_json: bool = True,
    use_messages_file: bool = False,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Call ``mmx text chat`` using ``MiniMax-M4`` by default.

    NEVER combines ``--quiet`` with ``--output json`` on ``text chat`` (thinking-only
    responses print empty stdout when combined).
    """
    mmx = resolve_mmx_cmd()
    args: list[str] = [mmx, "text", "chat", "--model", model, "--max-tokens", str(max_tokens)]
    tmp_file: Optional[Path] = None
    try:
        if use_messages_file:
            msgs: list[dict[str, str]] = []
            if system:
                msgs.append({"role": "system", "content": system})
            msgs.append({"role": "user", "content": prompt})
            fd, raw_path = tempfile.mkstemp(prefix="ws_msgs_", suffix=".json")
            os.close(fd)
            tmp_file = Path(raw_path)
            tmp_file.write_text(json.dumps(msgs, ensure_ascii=False), encoding="utf-8")
            args.extend(["--messages-file", _norm_path(tmp_file)])
        else:
            if system:
                args.extend(["--system", system])
            args.extend(["--message", f"user:{prompt}"])

        if temperature is not None:
            args.extend(["--temperature", str(temperature)])
        if output_json:
            args.extend(["--output", "json"])
        return _run_with_retry(args, runner=runner, retry_on_transport_error=False, model=model)
    finally:
        if tmp_file is not None and tmp_file.exists():
            try:
                tmp_file.unlink()
            except OSError:
                pass


def image_generate(
    *,
    prompt: str,
    output_dir: Optional[Path] = None,
    out_file: Optional[Path] = None,
    model: str = LATEST_MODELS["image"],
    aspect_ratio: Optional[str] = "3:2",
    size: Optional[str] = None,
    area: Optional[str] = "2K",
    output_format: Optional[str] = "jpg",
    ref_images: Optional[Sequence[str | Path]] = None,
    out_prefix: str = "asset",
    seed: Optional[int] = None,
    prompt_optimizer: bool = False,
    retry_on_transport_error: bool = True,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Invoke ``mmx image generate`` pinned to ``MiniMax-H3-Image`` by default."""
    mmx = resolve_mmx_cmd()
    args: list[str] = [mmx, "image", "generate", "--model", model, "--prompt", prompt]

    resolved_dir: Optional[Path] = None
    if out_file is not None:
        out_path = Path(out_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        resolved_dir = out_path.parent
        args.extend(["--out", _norm_path(out_path)])
    elif output_dir is not None:
        resolved_dir = Path(output_dir)
        resolved_dir.mkdir(parents=True, exist_ok=True)
        args.extend(["--out-dir", _norm_path(resolved_dir), "--out-prefix", out_prefix])

    is_h3 = model == "MiniMax-H3-Image"
    if size:
        if is_h3:
            args.extend(["--size", size])
        else:
            match = re.fullmatch(r"(\d+)x(\d+)", str(size).strip().lower())
            if match:
                args.extend(["--width", match.group(1), "--height", match.group(2)])
            elif aspect_ratio:
                args.extend(["--aspect-ratio", aspect_ratio])
    elif aspect_ratio:
        args.extend(["--aspect-ratio", aspect_ratio])

    if is_h3 and area and not size:
        args.extend(["--area", area])
    if is_h3 and output_format:
        args.extend(["--output-format", output_format])
    if seed is not None:
        args.extend(["--seed", str(seed)])
    if prompt_optimizer:
        args.append("--prompt-optimizer")
    for ref in ref_images or ():
        args.extend(["--image", _norm_path(ref)])
    args.append("--quiet")

    res = _run_with_retry(
        args,
        runner=runner,
        retry_on_transport_error=retry_on_transport_error,
        model=model,
        output_dir=resolved_dir,
    )
    if out_file is not None and res.ok and not res.output_path:
        res.output_path = str(out_file)
    return res


def video_generate(
    *,
    prompt: str,
    output_path: Optional[Path] = None,
    model: str = LATEST_MODELS["video"],
    image: Optional[str | Path] = None,
    last_frame: Optional[str | Path] = None,
    reference_images: Optional[Sequence[str | Path]] = None,
    duration: int = 5,
    resolution: str = "768P",
    ratio: str = "16:9",
    async_mode: bool = False,
    retry_on_transport_error: bool = True,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Invoke ``mmx video generate`` pinned to ``MiniMax-H3`` by default."""
    mmx = resolve_mmx_cmd()
    args: list[str] = [mmx, "video", "generate", "--model", model, "--prompt", prompt]
    if model == "MiniMax-H3":
        args.extend(["--duration", str(duration), "--resolution", resolution, "--ratio", ratio])
    if image:
        args.extend(["--image", _norm_path(image)])
    if last_frame:
        args.extend(["--last-frame", _norm_path(last_frame)])
    for ref in reference_images or ():
        args.extend(["--reference-image", _norm_path(ref)])
    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        args.extend(["--download", _norm_path(output_path)])
    if async_mode:
        args.append("--async")
    args.append("--quiet")

    out_dir = Path(output_path).parent if output_path is not None else None
    res = _run_with_retry(
        args,
        runner=runner,
        retry_on_transport_error=retry_on_transport_error,
        model=model,
        output_dir=out_dir,
    )
    if output_path is not None and res.ok and not res.output_path:
        res.output_path = str(output_path)
    return res


def speech_synthesize(
    *,
    text: str,
    output_path: Path,
    model: str = LATEST_MODELS["speech"],
    voice: str = "English_expressive_narrator",
    speed: Optional[float] = None,
    volume: Optional[float] = None,
    pitch: Optional[int] = None,
    emotion: Optional[str] = None,
    fmt: str = "mp3",
    sample_rate: Optional[int] = 32000,
    bitrate: Optional[int] = 128000,
    language: Optional[str] = None,
    retry_on_transport_error: bool = True,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Invoke ``mmx speech synthesize`` (``speech-2.8-hd``).

    On Windows, prefer ``speech_synthesize_direct`` when exact ``voice_modify``
    parameters or guaranteed non-truncated MP3 output are required.
    """
    mmx = resolve_mmx_cmd()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    args: list[str] = [
        mmx, "speech", "synthesize",
        "--model", model,
        "--text", text,
        "--voice", voice,
        "--format", fmt,
        "--out", _norm_path(out),
    ]
    if speed is not None:
        args.extend(["--speed", str(speed)])
    if volume is not None:
        args.extend(["--volume", str(volume)])
    if pitch is not None:
        args.extend(["--pitch", str(pitch)])
    if emotion:
        args.extend(["--emotion", emotion])
    if sample_rate is not None:
        args.extend(["--sample-rate", str(sample_rate)])
    if bitrate is not None:
        args.extend(["--bitrate", str(bitrate)])
    if language:
        args.extend(["--language", language])

    res = _run_with_retry(
        args,
        runner=runner,
        retry_on_transport_error=retry_on_transport_error,
        model=model,
        output_dir=out.parent,
    )
    if res.ok and not res.output_path:
        res.output_path = str(out)
    return res


def speech_synthesize_direct(
    *,
    text: str,
    output_path: Path,
    voice_id: str = "English_expressive_narrator",
    model: str = LATEST_MODELS["speech"],
    speed: float = 1.0,
    volume: float = 1.0,
    pitch: int = 0,
    intensity: Optional[int] = None,
    sample_rate: int = 32000,
    bitrate: int = 128000,
    fmt: str = "mp3",
    api_key: Optional[str] = None,
) -> InvokeResult:
    """Direct MiniMax ``t2a_v2`` HTTPS synthesis avoiding Windows CLI truncation."""
    key = api_key or resolve_api_key()
    if not key:
        return InvokeResult(
            action="speech.synthesize_direct",
            args=["POST", MINIMAX_T2A_URL],
            exit_code=2,
            stderr="Missing MiniMax API key (set MINIMAX_API_KEY or run `mmx auth login`).",
            model=model,
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    body_obj: dict[str, Any] = {
        "model": model,
        "text": text,
        "stream": False,
        "output_format": "hex",
        "voice_setting": {
            "voice_id": voice_id,
            "speed": speed,
            "vol": volume,
            "pitch": pitch,
        },
        "audio_setting": {
            "sample_rate": sample_rate,
            "bitrate": bitrate,
            "format": fmt,
            "channel": 1,
        },
    }
    if intensity is not None:
        body_obj["voice_modify"] = {"intensity": int(intensity)}

    start = time.monotonic()
    req = urllib.request.Request(
        MINIMAX_T2A_URL,
        data=json.dumps(body_obj, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
        audio_hex = (parsed.get("data") or {}).get("audio")
        if not audio_hex:
            return InvokeResult(
                action="speech.synthesize_direct",
                args=["POST", MINIMAX_T2A_URL],
                exit_code=1,
                stderr=f"t2a_v2 response missing data.audio: {parsed.get('base_resp')}",
                elapsed_sec=time.monotonic() - start,
                model=model,
                payload=parsed,
            )
        raw_bytes = bytes.fromhex(audio_hex)
        out.write_bytes(raw_bytes)
        return InvokeResult(
            action="speech.synthesize_direct",
            args=["POST", MINIMAX_T2A_URL],
            exit_code=0,
            stdout=str(out),
            output_path=str(out),
            elapsed_sec=time.monotonic() - start,
            model=model,
            payload={"bytes": len(raw_bytes)},
        )
    except Exception as exc:
        return InvokeResult(
            action="speech.synthesize_direct",
            args=["POST", MINIMAX_T2A_URL],
            exit_code=1,
            stderr=f"{type(exc).__name__}: {exc}",
            elapsed_sec=time.monotonic() - start,
            model=model,
        )


def speech_transcribe(
    *,
    audio_file: Path,
    model: str = LATEST_MODELS["asr"],
    response_format: str = "verbose_json",
    language: Optional[str] = None,
    timestamp_level: Optional[str] = "word",
    output_path: Optional[Path] = None,
    retry_on_transport_error: bool = True,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Invoke ``mmx speech transcribe`` (``asr-1.0``) for sentence/word alignment."""
    mmx = resolve_mmx_cmd()
    args: list[str] = [
        mmx, "speech", "transcribe",
        "--file", _norm_path(audio_file),
        "--model", model,
        "--response-format", response_format,
    ]
    if language:
        args.extend(["--language", language])
    if timestamp_level and response_format in ("verbose_json", "srt", "vtt"):
        args.extend(["--timestamp-level", timestamp_level])
    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        args.extend(["--out", _norm_path(output_path)])

    res = _run_with_retry(
        args,
        runner=runner,
        retry_on_transport_error=retry_on_transport_error,
        model=model,
        output_dir=Path(output_path).parent if output_path else None,
    )
    if output_path is not None and res.ok and not res.output_path:
        res.output_path = str(output_path)
    return res


def vision_describe(
    *,
    image_path: Path | str,
    prompt: str = "Inspect this web app screenshot for visual balance, contrast, and text legibility.",
    output_json: bool = True,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Invoke ``mmx vision describe`` (``MiniMax-VLM``) for visual QA."""
    mmx = resolve_mmx_cmd()
    args: list[str] = [
        mmx, "vision", "describe",
        "--image", _norm_path(image_path),
        "--prompt", prompt,
    ]
    if output_json:
        args.extend(["--output", "json", "--quiet"])
    return _run_with_retry(
        args,
        runner=runner,
        retry_on_transport_error=False,
        model=LATEST_MODELS["vision"],
    )


def search_query(
    *,
    query: str,
    output_json: bool = True,
    runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None,
) -> InvokeResult:
    """Invoke ``mmx search query`` for web research."""
    mmx = resolve_mmx_cmd()
    args: list[str] = [mmx, "search", "query", "--q", query]
    if output_json:
        args.extend(["--output", "json", "--quiet"])
    return _run_with_retry(args, runner=runner, retry_on_transport_error=False, model="minimax-search")


def music_generate(
    *,
    output_dir: Path,
    prompt: str,
    duration_sec: int = 60,
    lyrics: str = ".",
    instrumental: bool = True,
    model: str = LATEST_MODELS["music"],
) -> InvokeResult:
    """Generate music via ``music-3.0`` HTTP endpoint (blocks <= music-2.6)."""
    validated_model = validate_music_model(model)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    music_api_url = os.environ.get("WEBAPP_STARTER_MUSIC_API_URL", "").strip()
    if not music_api_url:
        return InvokeResult(
            action="music.generate",
            args=[],
            exit_code=2,
            stderr=(
                "Upstream mmx-cli >= 1.0.28 retired 'mmx music' because MiniMax Music 3.0 "
                "(music-3.0) moved to open-weights (MiniMaxAI/MiniMax-Music3). "
                "Set WEBAPP_STARTER_MUSIC_API_URL to a MiniMax-Music3 HTTP endpoint."
            ),
            model=validated_model,
        )
    start = time.monotonic()
    body = json.dumps({
        "model": validated_model,
        "prompt": prompt,
        "lyrics": lyrics,
        "duration_sec": duration_sec,
        "instrumental": instrumental,
    }).encode("utf-8")
    req = urllib.request.Request(
        music_api_url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = resp.read()
        out_file = out_dir / f"track-{int(time.time())}.mp3"
        out_file.write_bytes(raw)
        return InvokeResult(
            action="music.generate",
            args=["POST", music_api_url],
            exit_code=0,
            stdout=str(out_file),
            output_path=str(out_file),
            elapsed_sec=time.monotonic() - start,
            model=validated_model,
        )
    except Exception as exc:
        return InvokeResult(
            action="music.generate",
            args=["POST", music_api_url],
            exit_code=1,
            stderr=f"{type(exc).__name__}: {exc}",
            elapsed_sec=time.monotonic() - start,
            model=validated_model,
        )


def parse_quota_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize quota payloads from mmx 1.0.31 ``model_remains`` (timestamps are ms)."""
    if not isinstance(payload, dict):
        return {}
    remains = payload.get("model_remains")
    if remains is None and isinstance(payload.get("data"), dict):
        remains = payload["data"].get("model_remains")

    general_pct: Optional[float] = None
    video_pct: Optional[float] = None
    audio_pct: Optional[float] = None
    interval_remains_ms: Optional[int] = None

    if isinstance(remains, list):
        for item in remains:
            if not isinstance(item, dict):
                continue
            name = str(item.get("model_name") or "").lower()
            pct = item.get("current_interval_remaining_percent")
            rem_ms = item.get("remains_time")
            if interval_remains_ms is None and rem_ms is not None:
                interval_remains_ms = int(rem_ms)
            if name == "general":
                general_pct = pct
            elif name == "video":
                video_pct = pct
            elif name in ("speech", "audio", "tts"):
                audio_pct = pct
        return {
            "general_pct": general_pct,
            "video_pct": video_pct,
            "audio_pct": audio_pct,
            "interval_remains_ms": interval_remains_ms or 0,
            "model_remains": remains,
        }
    return {
        "general_pct": payload.get("general_pct"),
        "video_pct": payload.get("video_pct"),
        "audio_pct": payload.get("audio_pct"),
        "interval_remains_ms": payload.get("interval_remains_ms", 0),
    }


def quota_show(*, runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None) -> Optional[dict[str, Any]]:
    """Run ``mmx quota show --output json --quiet`` and return normalized quota data."""
    mmx = resolve_mmx_cmd()
    cmd = [mmx, "quota", "show", "--output", "json", "--quiet"]
    res = runner(cmd) if runner else default_run(cmd, timeout=15)
    if not res.ok:
        return None
    try:
        parsed = json.loads(res.stdout)
    except json.JSONDecodeError:
        return None
    return parse_quota_payload(parsed)


def _mask_key(key: Any) -> Optional[str]:
    if not key or not isinstance(key, str):
        return None
    if len(key) <= 10:
        return "***"
    return f"{key[:4]}...{key[-4:]}"


MIN_MMX_VERSION: tuple[int, int, int] = (1, 0, 31)
_MMX_VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def parse_mmx_version(text: str | None) -> tuple[int, int, int] | None:
    """``(major, minor, patch)`` from ``mmx --version`` output such as ``mmx 1.0.31``."""
    match = _MMX_VERSION_RE.search(text or "")
    return tuple(int(part) for part in match.groups()) if match else None  # type: ignore[return-value]


def mmx_doctor(*, runner: Optional[Callable[[Sequence[str]], InvokeResult]] = None) -> dict[str, Any]:
    """Inspect optional local mmx installation, version, auth status, and latest pinned models."""
    exec_fn = runner or (lambda cmd: default_run(cmd, timeout=12))
    cmd = resolve_mmx_cmd()
    ver_res = exec_fn([cmd, "--version"])
    installed = ver_res.ok and "mmx" in ver_res.stdout.lower()
    version = ver_res.stdout.strip().splitlines()[0] if installed and ver_res.stdout.strip() else None
    parsed = parse_mmx_version(version) if installed else None
    # Installed is not enough: older mmx releases miss flags this client relies on.
    supported = (parsed is not None and parsed >= MIN_MMX_VERSION) if installed else None

    auth_ok = False
    auth_method = None
    auth_source = None
    key_preview = None
    quota_summary = None

    if installed:
        auth_res = exec_fn([cmd, "auth", "status", "--output", "json"])
        if auth_res.ok and auth_res.stdout.strip():
            try:
                auth_json = json.loads(auth_res.stdout)
                auth_method = auth_json.get("method")
                auth_source = auth_json.get("source")
                key_preview = _mask_key(auth_json.get("key"))
                auth_ok = bool(auth_method)
                usage = auth_json.get("usage")
                if isinstance(usage, dict):
                    quota_summary = parse_quota_payload(usage)
            except json.JSONDecodeError:
                pass

    return {
        "optional": True,
        "installed": installed,
        "cmd": cmd,
        "version": version,
        "min_version": ".".join(map(str, MIN_MMX_VERSION)),
        "supported": supported,
        "auth_ok": auth_ok,
        "auth_method": auth_method,
        "auth_source": auth_source,
        "key_preview": key_preview,
        "latest_models": dict(LATEST_MODELS),
        "modalities": list(SUPPORTED_MODALITIES),
        "quota": {
            "general_pct": quota_summary.get("general_pct") if quota_summary else None,
            "video_pct": quota_summary.get("video_pct") if quota_summary else None,
            "interval_remains_ms": quota_summary.get("interval_remains_ms") if quota_summary else None,
        },
    }
