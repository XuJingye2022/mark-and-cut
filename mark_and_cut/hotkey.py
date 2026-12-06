"""按键状态查询。用 GetAsyncKeyState 轮询，不用全局钩子。

全局钩子在部分环境下收不到事件（高权限窗口、安全软件、受限会话）。
GetAsyncKeyState 只是查询，不需要管理员权限，也不装钩子。
"""

from __future__ import annotations

import ctypes

try:
    _USER32 = ctypes.windll.user32
except AttributeError as error:  # 非 Windows
    raise RuntimeError("按键查询只支持 Windows") from error

_KEY_CODES: dict[str, int] = {
    **{f"f{number}": 0x6F + number for number in range(1, 25)},
    **{chr(code): code - 32 for code in range(ord("a"), ord("z") + 1)},
    **{str(digit): 0x30 + digit for digit in range(10)},
    **{f"numpad{digit}": 0x60 + digit for digit in range(10)},
    "space": 0x20,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "tab": 0x09,
    "backspace": 0x08,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "insert": 0x2D,
    "delete": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
}


class Hotkey:
    """配置里的一个按键。"""

    def __init__(self, name: str) -> None:
        key = str(name).strip().lower()
        if key not in _KEY_CODES:
            raise ValueError(f"不认识的按键：{name}")
        self._vk = _KEY_CODES[key]

    @property
    def is_pressed(self) -> bool:
        return bool(_USER32.GetAsyncKeyState(self._vk) & 0x8000)
