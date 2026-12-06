"""时间格式：解析、格式化，以及能否写出合法文件名的校验。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

ILLEGAL_FILENAME_CHARS = '<>:"/\\|?*'
SAMPLE = datetime(2026, 1, 2, 3, 4, 5)


@dataclass(frozen=True)
class Naming:
    """一个时间格式。解析、格式化、导出命名都从这里走。"""

    fmt: str

    @classmethod
    def parse(cls, fmt: str) -> "Naming":
        """校验格式。不合法时抛 ValueError，消息里带原因。"""
        text = str(fmt).strip()
        if not text:
            raise ValueError("FORMAT 不能为空")
        try:
            sample = SAMPLE.strftime(text)
        except (ValueError, TypeError) as error:
            raise ValueError(f"FORMAT 不是合法的时间格式：{text}") from error

        illegal = [char for char in ILLEGAL_FILENAME_CHARS if char in sample]
        if illegal:
            raise ValueError(f"FORMAT 会产生非法文件名：{text}（含 {' '.join(illegal)}）")
        if sample.endswith((" ", ".")):
            raise ValueError(f"FORMAT 的结果不能以空格或点结尾：{text}")
        return cls(text)

    def parse_stem(self, stem: str) -> datetime | None:
        """把文件名主干解析成时间。解析不了返回 None。"""
        try:
            return datetime.strptime(stem, self.fmt)
        except (ValueError, TypeError):
            return None

    def format(self, moment: datetime) -> str:
        return moment.strftime(self.fmt)
