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

# 可以写进 settings.toml 的 KEY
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

# 只用于显示，方便诊断时认出按了什么键
_DISPLAY_NAMES: dict[int, str] = {
    **{0x6F + number: f"F{number}" for number in range(1, 25)},
    **{code: chr(code) for code in range(0x41, 0x5B)},
    **{0x30 + digit: str(digit) for digit in range(10)},
    **{0x60 + digit: f"小键盘{digit}" for digit in range(10)},
    0x20: "空格",
    0x0D: "回车",
    0x1B: "Esc",
    0x09: "Tab",
    0x08: "退格",
    0x26: "↑",
    0x28: "↓",
    0x25: "←",
    0x27: "→",
    0x2D: "Insert",
    0x2E: "Delete",
    0x24: "Home",
    0x23: "End",
    0x21: "PageUp",
    0x22: "PageDown",
    0x11: "Ctrl",
    0x10: "Shift",
    0x12: "Alt",
    0x5B: "Win",
    0x14: "CapsLock",
    0x90: "NumLock",
    0x91: "ScrollLock",
    0x2C: "PrintScreen",
    0x13: "Pause",
    0x5D: "菜单键",
    0xAD: "静音",
    0xAE: "音量减",
    0xAF: "音量加",
    0xB0: "下一曲",
    0xB1: "上一曲",
    0xB2: "停止播放",
    0xB3: "播放/暂停",
    0xA6: "浏览器后退",
    0xA7: "浏览器前进",
    0xA8: "浏览器刷新",
    0xAC: "浏览器主页",
    0xAA: "浏览器搜索",
}


def key_name(vk: int) -> str:
    """虚拟键码的名字。不认识的返回 VK_0x.. 形式。"""
    return _DISPLAY_NAMES.get(vk, f"VK_0x{vk:02X}")


def pressed_keys() -> set[int]:
    """当前按下的所有虚拟键码。"""
    state = _USER32.GetAsyncKeyState
    return {vk for vk in range(0x01, 0x100) if state(vk) & 0x8000}


class Hotkey:
    """配置里的一个按键。"""

    def __init__(self, name: str) -> None:
        key = str(name).strip().lower()
        if key not in _KEY_CODES:
            raise ValueError(f"不认识的按键：{name}")
        self._vk = _KEY_CODES[key]

    @property
    def vk(self) -> int:
        return self._vk

    @property
    def is_pressed(self) -> bool:
        return bool(_USER32.GetAsyncKeyState(self._vk) & 0x8000)

    def __str__(self) -> str:
        return f"{key_name(self._vk)}（VK=0x{self._vk:02X}）"
