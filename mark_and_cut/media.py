"""ffmpeg 与 ffprobe 的封装。失败一律抛 MediaError。"""

from __future__ import annotations

import subprocess
from pathlib import Path

ENCODER_ARGS = {
    # 显卡编码保持脚本原来的参数，输出质量与以前一致
    "nvenc": ["-c:v", "h264_nvenc", "-b:v", "7M", "-preset", "slow", "-crf", "20"],
    "qsv": ["-c:v", "h264_qsv", "-b:v", "7M", "-preset", "slow"],
    "x264": ["-c:v", "libx264", "-crf", "20", "-preset", "slow"],
}
FFMPEG_ENCODER_NAMES = {"nvenc": "h264_nvenc", "qsv": "h264_qsv", "x264": "libx264"}
ENCODER_ORDER = ("nvenc", "qsv", "x264")

_ENCODERS_TEXT: str | None = None


class MediaError(RuntimeError):
    """ffmpeg 或 ffprobe 执行失败。"""


def pick_encoder(mode: str = "auto") -> str:
    """按配置选编码器。auto 按 nvenc、qsv、x264 的顺序找第一个能用的。"""
    if mode != "auto":
        if not _is_available(mode):
            raise MediaError(f"ffmpeg 里没有 {FFMPEG_ENCODER_NAMES[mode]} 编码器")
        return mode
    for candidate in ENCODER_ORDER:
        if _is_available(candidate):
            return candidate
    raise MediaError("ffmpeg 里没有可用的 H.264 编码器")


def _is_available(mode: str) -> bool:
    return FFMPEG_ENCODER_NAMES[mode] in _encoders_text()


def _encoders_text() -> str:
    global _ENCODERS_TEXT
    if _ENCODERS_TEXT is None:
        result = _run(["ffmpeg", "-hide_banner", "-encoders"], "读取编码器列表失败")
        _ENCODERS_TEXT = result.stdout
    return _ENCODERS_TEXT


def probe_duration(path: Path) -> float:
    """读取视频时长，单位秒。"""
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    result = _run(command, "读取时长失败")
    try:
        return float(result.stdout.strip().splitlines()[0])
    except (ValueError, IndexError) as error:
        raise MediaError(f"读取时长失败：{path}：返回内容不是数字") from error


def extract_frame(source: Path, second: float, output: Path) -> None:
    """截取 `source` 在 `second` 处的一帧。"""
    _run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{second:.3f}",
            "-i",
            str(source),
            "-frames:v",
            "1",
            str(output),
        ],
        "截帧失败",
    )


def cut_clip(source: Path, begin: float, end: float, output: Path, encoder: str = "auto") -> None:
    """把 `source` 的 `begin` 到 `end` 剪出来。"""
    if end <= begin:
        raise MediaError(f"结束时间 {end:.3f}s 不大于开始时间 {begin:.3f}s")
    _run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{begin:.3f}",
            "-i",
            str(source),
            "-t",
            f"{end - begin:.3f}",
            *ENCODER_ARGS[pick_encoder(encoder)],
            "-c:a",
            "copy",
            "-map",
            "0",
            str(output),
        ],
        "剪辑失败",
    )


def _run(command: list[str], error_prefix: str) -> subprocess.CompletedProcess:
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise MediaError(f"{error_prefix}：{_last_lines(result.stderr)}（退出码 {result.returncode}）")
    return result


def _last_lines(text: str, count: int = 3) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return " | ".join(lines[-count:]) if lines else "无输出"
