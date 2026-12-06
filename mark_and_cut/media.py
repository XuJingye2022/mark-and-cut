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


class Media:
    """这台机器上的 ffmpeg。prepare 之后才知道能不能剪。"""

    def __init__(self, encoder_mode: str = "auto") -> None:
        self._mode = encoder_mode
        self._encoder: str | None = None
        self._encoders_text: str | None = None

    def prepare(self) -> None:
        """确认 ffmpeg 可用、编码器可用。失败抛 MediaError。"""
        _run(["ffmpeg", "-hide_banner", "-version"], "找不到 ffmpeg")
        self._encoder = self._pick_encoder()

    def frame_at(self, source: Path, second: float, target: Path) -> None:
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
                str(target),
            ],
            "截帧失败",
        )
        _expect_artifact(target)

    def clip(self, source: Path, begin: float, end: float, target: Path) -> None:
        """把 `source` 的 `begin` 到 `end` 剪出来。"""
        if end <= begin:
            raise MediaError(f"结束时间 {end:.3f}s 不大于开始时间 {begin:.3f}s")
        if self._encoder is None:
            raise MediaError("还没有 prepare，不知道该用哪个编码器")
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
                *ENCODER_ARGS[self._encoder],
                "-c:a",
                "copy",
                "-map",
                "0",
                str(target),
            ],
            "剪辑失败",
        )
        _expect_artifact(target)

    def _pick_encoder(self) -> str:
        if self._mode != "auto":
            if not self._is_available(self._mode):
                raise MediaError(f"ffmpeg 里没有 {FFMPEG_ENCODER_NAMES[self._mode]} 编码器")
            return self._mode
        for candidate in ENCODER_ORDER:
            if self._is_available(candidate):
                return candidate
        raise MediaError("ffmpeg 里没有可用的 H.264 编码器")

    def _is_available(self, mode: str) -> bool:
        return FFMPEG_ENCODER_NAMES[mode] in self._encoder_list()

    def _encoder_list(self) -> str:
        if self._encoders_text is None:
            self._encoders_text = _run(
                ["ffmpeg", "-hide_banner", "-encoders"], "读取编码器列表失败"
            ).stdout
        return self._encoders_text


def _expect_artifact(target: Path) -> None:
    try:
        size = target.stat().st_size
    except OSError as error:
        raise MediaError(f"没有生成产物：{target}") from error
    if size <= 0:
        raise MediaError(f"产物是空文件：{target}")


def _run(command: list[str], error_prefix: str) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as error:
        raise MediaError(f"{error_prefix}：找不到可执行文件 {command[0]}") from error
    if result.returncode != 0:
        raise MediaError(f"{error_prefix}：{_last_lines(result.stderr)}（退出码 {result.returncode}）")
    return result


def _last_lines(text: str, count: int = 3) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return " | ".join(lines[-count:]) if lines else "无输出"
