"""按键手势：把按下与释放判定成一次标记。不碰界面、不读时钟。"""

from __future__ import annotations

from datetime import datetime

from .markers import Kind, Marker


class Gesture:
    """一次按键从按下到释放的判定。

    时间由调用方传入，所以同一串时间戳可以重放出同样的结果。
    """

    def __init__(self, tap_threshold: float, hold_limit: float) -> None:
        self._tap_threshold = tap_threshold
        self._hold_limit = hold_limit
        self._pressed_at: float | None = None
        self._emitted = False

    def press(self, moment: float) -> bool:
        """按下。返回真表示这次按下被接受，调用方可以安排长按超时。"""
        if self._pressed_at is not None:
            return False
        self._pressed_at = moment
        self._emitted = False
        return True

    def release(self, moment: float) -> Marker | None:
        """释放。返回本次手势对应的标记，或 None。"""
        if self._pressed_at is None:
            return None
        pressed_at = self._pressed_at
        held = moment - pressed_at
        self._pressed_at = None
        if self._emitted:
            return None
        return self._mark(pressed_at, Kind.PIC if held < self._tap_threshold else Kind.VID)

    def timeout(self, moment: float) -> Marker | None:
        """按住到 hold_limit 还没松手。返回标记，或 None。"""
        if self._pressed_at is None or self._emitted:
            return None
        if moment - self._pressed_at < self._hold_limit:
            return None
        pressed_at = self._pressed_at
        self._pressed_at = None
        return self._mark(pressed_at, Kind.VID)

    def _mark(self, pressed_at: float, kind: Kind) -> Marker:
        self._emitted = True
        return Marker(datetime.fromtimestamp(pressed_at), kind)
