"""ffmpeg 与 ffprobe 的封装。失败一律抛 MediaError。"""

from __future__ import annotations

import subprocess
from pathlib import Path

ENCODER_ARGS = [
    "-c:v",
    "h264_nvenc",
    "-b:v",
    "7M",
    "-preset",
    "slow",
    "-crf",
    "20",
    "-c:a",
    "copy",
    "-map",
    "0",
]


class MediaError(RuntimeError):
    """ffmpeg 或 ffprobe 执行失败。"""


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


def cut_clip(source: Path, begin: float, end: float, output: Path) -> None:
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
            *ENCODER_ARGS,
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
