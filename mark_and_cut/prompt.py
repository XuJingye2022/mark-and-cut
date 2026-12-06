"""屏幕浮窗与提示音。不阻塞事件循环。"""

from __future__ import annotations

import subprocess
import tkinter as tk
from pathlib import Path

WIDTH = 120
HEIGHT = 60


class Prompter:
    """在给定的 Tk 根窗口上弹出短提示。"""

    def __init__(self, root: tk.Tk, sound: Path | None = None, duration_ms: int = 2000) -> None:
        self._root = root
        self._sound = sound
        self._duration_ms = duration_ms

    def show(self, text: str) -> None:
        self._play_sound()
        window = tk.Toplevel(self._root)
        window.overrideredirect(True)
        window.attributes("-alpha", 0.5)
        window.attributes("-topmost", True)
        window.geometry(f"{WIDTH}x{HEIGHT}+-200+50")
        label = tk.Label(window, text=text, font=("华文中宋", 20))
        label.place(relx=0.5, rely=0.5, anchor="center")
        _slide_in(window, x=-200, y=50)
        window.after(self._duration_ms, window.destroy)

    def _play_sound(self) -> None:
        if self._sound is None or not self._sound.is_file():
            return
        try:
            subprocess.Popen(
                ["ffplay", "-loglevel", "quiet", "-nodisp", "-autoexit", str(self._sound)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            pass


def _slide_in(window: tk.Toplevel, x: int, y: int) -> None:
    """从左侧滑入，每步减速。"""
    step = 40

    def move() -> None:
        nonlocal x, step
        if x >= 15 or step <= 0:
            return
        x += step
        step -= 1
        window.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")
        window.after(50, move)

    move()
