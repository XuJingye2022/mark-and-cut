"""标记：类型、条目与 CSV 读写。文件是无表头的两列 CSV：时间、类型。"""

from __future__ import annotations

import csv
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

from .naming import Naming

Warn = Callable[[str], None]


class Kind(Enum):
    """一次按键产生的标记类型。"""

    PIC = "pic"
    VID = "vid"

    @property
    def extension(self) -> str:
        return ".png" if self is Kind.PIC else ".mp4"

    @property
    def label(self) -> str:
        return "截图" if self is Kind.PIC else "录屏"


@dataclass(frozen=True)
class Marker:
    """一次按键打点。"""

    at: datetime
    kind: Kind

    def file_name(self, naming: Naming) -> str:
        """导出文件名。"""
        return naming.format(self.at) + self.kind.extension


def read(path: Path, naming: Naming, on_warn: Warn | None = None) -> list[Marker]:
    """读取标记。文件不存在时返回空列表，坏行跳过。"""
    if not path.is_file():
        return []

    warn = on_warn or _default_warn
    markers: list[Marker] = []
    with path.open(newline="", encoding="utf-8") as file:
        for line_no, row in enumerate(csv.reader(file), start=1):
            if not row:
                continue
            if len(row) != 2:
                warn(f"{path} 第 {line_no} 行不是两列，已跳过")
                continue
            at = naming.parse_stem(row[0].strip())
            if at is None:
                warn(f"{path} 第 {line_no} 行的时间无法解析，已跳过")
                continue
            try:
                kind = Kind(row[1].strip())
            except ValueError:
                warn(f"{path} 第 {line_no} 行的类型 {row[1].strip()!r} 不认识，已跳过")
                continue
            markers.append(Marker(at, kind))
    return markers


def append(path: Path, marker: Marker, naming: Naming) -> None:
    """把一条标记追加到文件末尾。"""
    with path.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(_row(marker, naming))


def write(path: Path, markers: Iterable[Marker], naming: Naming) -> None:
    """用给定标记覆盖写入文件。"""
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        for marker in markers:
            writer.writerow(_row(marker, naming))


def _row(marker: Marker, naming: Naming) -> list[str]:
    return [naming.format(marker.at), marker.kind.value]


def _default_warn(message: str) -> None:
    print(f"[警告] {message}", file=sys.stderr)
