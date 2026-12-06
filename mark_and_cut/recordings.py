"""扫描录屏目录，并把标记匹配到视频。"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .media import MediaError, probe_duration
from .naming import Naming

Warn = Callable[[str], None]
Probe = Callable[[Path], float]


@dataclass(frozen=True)
class Recording:
    """录屏目录里的一个视频。文件名就是它的开始时间。"""

    path: Path
    start: datetime
    duration: float

    @property
    def end(self) -> datetime:
        return self.start + timedelta(seconds=self.duration)

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment <= self.end


def scan(
    folder: Path,
    naming: Naming,
    probe: Probe = probe_duration,
    on_warn: Warn | None = None,
) -> list[Recording]:
    """扫描目录里的 mp4。无法解析文件名或时长的文件会被跳过。"""
    warn = on_warn or _default_warn
    if not folder.is_dir():
        warn(f"录屏目录不存在：{folder}")
        return []

    found: list[Recording] = []
    for entry in sorted(folder.iterdir()):
        if not entry.is_file() or entry.suffix.lower() != ".mp4":
            continue
        start = naming.parse_stem(entry.stem)
        if start is None:
            warn(f"文件名不是时间戳，已跳过：{entry.name}")
            continue
        try:
            duration = probe(entry)
        except MediaError as error:
            warn(str(error))
            continue
        found.append(Recording(entry, start, duration))

    found.sort(key=lambda item: item.start)
    return found


def find(recordings: Iterable[Recording], moment: datetime) -> Recording | None:
    """找出包含该时刻的视频。重叠时取最早开始的那个。"""
    for recording in recordings:
        if recording.contains(moment):
            return recording
    return None


def _default_warn(message: str) -> None:
    print(f"[警告] {message}", file=sys.stderr)
