"""标记：类型、条目与 CSV 读写。文件是无表头的两列 CSV：时间、类型。"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

from .naming import Naming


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


@dataclass(frozen=True)
class MarkerFile:
    """一个标记文件的内容。解析不了的行原样留在 malformed 里。"""

    markers: tuple[Marker, ...]
    malformed: tuple[str, ...]

    def __bool__(self) -> bool:
        return bool(self.markers)


def read(path: Path, naming: Naming) -> MarkerFile:
    """读取标记。文件不存在时返回空结果。"""
    if not path.is_file():
        return MarkerFile((), ())

    markers: list[Marker] = []
    malformed: list[str] = []
    with path.open(newline="", encoding="utf-8") as file:
        for raw in file:
            line = raw.rstrip("\r\n")
            if not line.strip():
                continue
            marker = _parse_row(next(csv.reader([line])), naming)
            if marker is None:
                malformed.append(line)
                continue
            markers.append(marker)
    return MarkerFile(tuple(markers), tuple(malformed))


def append(path: Path, marker: Marker, naming: Naming) -> None:
    """把一条标记追加到文件末尾。"""
    with path.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(_row(marker, naming))


def write(path: Path, markers: Iterable[Marker], naming: Naming, extra: Iterable[str] = ()) -> None:
    """用给定标记覆盖写入文件，再把 `extra` 逐行原样追加。

    `extra` 是读进来时解析不了的行。它们不参与导出，但不能丢。
    """
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        for marker in markers:
            writer.writerow(_row(marker, naming))
        for line in extra:
            file.write(line + "\n")


def _parse_row(row: list[str], naming: Naming) -> Marker | None:
    if len(row) != 2:
        return None
    at = naming.parse_stem(row[0].strip())
    if at is None:
        return None
    try:
        kind = Kind(row[1].strip())
    except ValueError:
        return None
    return Marker(at, kind)


def _row(marker: Marker, naming: Naming) -> list[str]:
    return [naming.format(marker.at), marker.kind.value]
