"""标记文件的读写。文件是无表头的两列 CSV：时间、类型。"""

from __future__ import annotations

import csv
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

PIC = "pic"
VID = "vid"
KINDS = (PIC, VID)

Warn = Callable[[str], None]


@dataclass(frozen=True)
class Marker:
    """一次按键打点。"""

    at: datetime
    kind: str


def read(path: Path, fmt: str, on_warn: Warn | None = None) -> list[Marker]:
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
            try:
                at = datetime.strptime(row[0].strip(), fmt)
            except ValueError:
                warn(f"{path} 第 {line_no} 行的时间无法解析，已跳过")
                continue
            kind = row[1].strip()
            if kind not in KINDS:
                warn(f"{path} 第 {line_no} 行的类型 {kind!r} 不认识，已跳过")
                continue
            markers.append(Marker(at, kind))
    return markers


def append(path: Path, marker: Marker, fmt: str) -> None:
    """把一条标记追加到文件末尾。"""
    with path.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow([marker.at.strftime(fmt), marker.kind])


def write(path: Path, markers: list[Marker], fmt: str) -> None:
    """用给定标记覆盖写入文件。"""
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        for marker in markers:
            writer.writerow([marker.at.strftime(fmt), marker.kind])


def output_name(marker: Marker, fmt: str) -> str:
    """标记对应的导出文件名。"""
    return marker.at.strftime(fmt) + (".png" if marker.kind == PIC else ".mp4")


def _default_warn(message: str) -> None:
    print(f"[警告] {message}", file=sys.stderr)
