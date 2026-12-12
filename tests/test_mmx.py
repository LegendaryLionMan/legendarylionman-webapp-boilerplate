"""Unit tests for optional MiniMax mmx 1.0.31+ multimodal client."""
from __future__ import annotations

from pathlib import Path
import pytest

from webapp_starter import mmx


def _fake_runner(captured: list[list[str]], stdout: str = "", rc: int = 0):
    def _run(args):
        captured.append(list(args))
        return mmx.InvokeResult(action="test", args=list(args), exit_code=rc, stdout=stdout)
    return _run


def test_latest_models_pinned_to_m4_and_h3():
    assert mmx.LATEST_MODELS["text"] == "MiniMax-M4"
    assert mmx.LATEST_MODELS["text_fast"] == "MiniMax-M3.1-Flash"
    assert mmx.LATEST_MODELS["image"] == "MiniMax-H3-Image"
    assert mmx.LATEST_MODELS["video"] == "MiniMax-H3"
    assert mmx.LATEST_MODELS["speech"] == "speech-2.8-hd"
    assert mmx.LATEST_MODELS["asr"] == "asr-1.0"
    assert mmx.LATEST_MODELS["vision"] == "MiniMax-VLM"
    assert mmx.LATEST_MODELS["music"] == "music-3.0"


def test_text_chat_uses_minimax_m4_and_never_combines_quiet_with_json():
    captured: list[list[str]] = []
    res = mmx.text_chat(
        "Summarize cross-device UX rules",
        system="Architect",
        output_json=True,
        runner=_fake_runner(captured, stdout='{"ok":true}'),
    )
    assert res.ok
    cmd = captured[0]
    assert cmd[cmd.index("--model") + 1] == "MiniMax-M4"
    assert cmd[cmd.index("--output") + 1] == "json"
    assert "--quiet" not in cmd


def test_text_chat_messages_file_cleans_up_temp_file():
    captured: list[list[str]] = []
    res = mmx.text_chat(
        '{"prompt":"long json payload"}',
        system="JSON mode",
        use_messages_file=True,
        runner=_fake_runner(captured, stdout='{"ok":true}'),
    )
    assert res.ok
    cmd = captured[0]
    assert "--messages-file" in cmd
    temp_path = Path(cmd[cmd.index("--messages-file") + 1])
    assert not temp_path.exists()


def test_image_generate_uses_h3_image_with_correct_flags(tmp_path: Path):
    captured: list[list[str]] = []
    out_img = tmp_path / "hero.jpg"
    ref_img = tmp_path / "ref.jpg"
    res = mmx.image_generate(
        prompt="Midnight gold UI illustration",
        out_file=out_img,
        ref_images=[ref_img],
        runner=_fake_runner(captured),
    )
    assert res.ok
    cmd = captured[0]
    assert cmd[cmd.index("--model") + 1] == "MiniMax-H3-Image"
    assert "--aspect-ratio" in cmd and "--aspect" not in cmd
    assert "--out" in cmd and "--output" not in cmd
    assert "--area" in cmd and cmd[cmd.index("--area") + 1] == "2K"
    assert "--image" in cmd and str(ref_img) in cmd


def test_video_generate_uses_minimax_h3(tmp_path: Path):
    captured: list[list[str]] = []
    out_vid = tmp_path / "clip.mp4"
    res = mmx.video_generate(
        prompt="Smooth studio motion",
        output_path=out_vid,
        duration=5,
        ratio="16:9",
        runner=_fake_runner(captured),
    )
    assert res.ok
    cmd = captured[0]
    assert cmd[cmd.index("--model") + 1] == "MiniMax-H3"
    assert cmd[cmd.index("--duration") + 1] == "5"
    assert cmd[cmd.index("--ratio") + 1] == "16:9"


def test_speech_asr_and_vision_commands(tmp_path: Path):
    captured: list[list[str]] = []
    audio = tmp_path / "voice.mp3"
    shot = tmp_path / "shot.png"

    s_res = mmx.speech_synthesize(text="Hello", output_path=audio, runner=_fake_runner(captured))
    assert s_res.ok
    assert captured[-1][captured[-1].index("--model") + 1] == "speech-2.8-hd"

    a_res = mmx.speech_transcribe(audio_file=audio, runner=_fake_runner(captured))
    assert a_res.ok
    assert captured[-1][captured[-1].index("--model") + 1] == "asr-1.0"
    assert "--timestamp-level" in captured[-1]

    v_res = mmx.vision_describe(image_path=shot, runner=_fake_runner(captured))
    assert v_res.ok
    assert v_res.model == "MiniMax-VLM"


def test_music_policy_blocks_legacy_models():
    assert mmx.validate_music_model("music-3.0") == "music-3.0"
    assert mmx.validate_music_model("MiniMax-Music3") == "MiniMax-Music3"
    for blocked in ("music-2.6", "music-2.5+", "music-2.0", "music-1.0"):
        with pytest.raises(ValueError, match="Blocked music model"):
            mmx.validate_music_model(blocked)


def test_transport_retry_on_rc_6(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    calls = {"n": 0}
    monkeypatch.setattr(mmx.time, "sleep", lambda _s: None)

    def _flaky(args):
        calls["n"] += 1
        rc = mmx.MMX_RETRY_RC if calls["n"] == 1 else 0
        return mmx.InvokeResult(action="image generate", args=list(args), exit_code=rc)

    res = mmx.image_generate(prompt="retry test", out_file=tmp_path / "a.jpg", runner=_flaky)
    assert res.ok
    assert res.retried is True
    assert calls["n"] == 2


def test_parse_quota_and_mask_key():
    raw = {
        "model_remains": [
            {"model_name": "general", "current_interval_remaining_percent": 92, "remains_time": 1800000},
            {"model_name": "video", "current_interval_remaining_percent": 100, "remains_time": 3600000},
        ]
    }
    parsed = mmx.parse_quota_payload(raw)
    assert parsed["general_pct"] == 92
    assert parsed["video_pct"] == 100
    assert parsed["interval_remains_ms"] == 1800000
    assert mmx.parse_quota_payload({"data": raw})["general_pct"] == 92
    assert mmx._mask_key("sk-1234567890abcdef") == "sk-1...cdef"
    assert mmx._mask_key("short") == "***"
    assert mmx._mask_key(None) is None


def test_extract_output_path_keeps_the_windows_drive_letter():
    assert mmx.extract_output_path("C:\\Temp\\out.png") == str(Path("C:\\Temp\\out.png"))
    assert mmx.extract_output_path('"D:/renders/clip.mp4"') == str(Path("D:/renders/clip.mp4"))
    assert mmx.extract_output_path("/tmp/voice.mp3") == str(Path("/tmp/voice.mp3"))
    assert mmx.extract_output_path("Saved to: C:\\Temp\\out.png") == str(Path("C:\\Temp\\out.png"))


def test_failed_call_never_reports_an_older_file_as_output(tmp_path: Path):
    stale = tmp_path / "asset-old.jpg"
    stale.write_bytes(b"old")
    failing = lambda args: mmx.InvokeResult(action="image generate", args=list(args), exit_code=1, stderr="boom")  # noqa: E731
    res = mmx.image_generate(prompt="x", output_dir=tmp_path, runner=failing, retry_on_transport_error=False)
    assert not res.ok
    assert res.output_path is None


def test_successful_call_ignores_files_older_than_the_call(tmp_path: Path):
    import os
    import time

    stale = tmp_path / "asset-old.jpg"
    stale.write_bytes(b"old")
    os.utime(stale, (time.time() - 3600, time.time() - 3600))

    def _writes_new(args):
        (tmp_path / "asset-new.jpg").write_bytes(b"new")
        return mmx.InvokeResult(action="image generate", args=list(args), exit_code=0)

    res = mmx.image_generate(prompt="x", output_dir=tmp_path, runner=_writes_new)
    assert res.ok
    assert Path(res.output_path).name == "asset-new.jpg"
