"""读取 settings.toml、解析路径并校验。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 及更早
    import toml  # type: ignore[no-redef]

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_PATH = BASE_DIR / "settings.toml"
DEFAULT_SOUND = BASE_DIR / "sound" / "5c88.mp3"

REQUIRED_KEYS = ("GAME_ALBUM", "GAME_RECORDING_FOLDER", "KEY", "FORMAT")


class ConfigError(RuntimeError):
    """配置文件缺失或内容不合法。"""


@dataclass(frozen=True)
class Config:
    """一次运行需要的全部配置。"""

    album: Path
    recordings: Path
    key: str
    fmt: str
    clip_seconds: float = 30.0
    tap_threshold: float = 0.25
    hold_limit: float = 0.5
    prompt_sound: Path | None = DEFAULT_SOUND
    prompt_ms: int = 2000

    @property
    def marker_file(self) -> Path:
        return self.album / "screen_record_data.csv"


def load_config(path: Path | None = None) -> Config:
    """读取配置文件。相对路径以配置文件所在目录为基准。"""
    settings_path = Path(path or DEFAULT_SETTINGS_PATH).resolve()
    raw = _read_toml(settings_path)

    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ConfigError(f"{settings_path} 缺少配置项：{', '.join(missing)}")

    base = settings_path.parent
    key = str(raw["KEY"]).strip()
    fmt = str(raw["FORMAT"]).strip()

    if not key:
        raise ConfigError("KEY 不能为空")
    try:
        datetime.now().strftime(fmt)
    except (ValueError, TypeError) as error:
        raise ConfigError(f"FORMAT 不是合法的时间格式：{fmt}") from error

    return Config(
        album=_resolve(str(raw["GAME_ALBUM"]), base),
        recordings=_resolve(str(raw["GAME_RECORDING_FOLDER"]), base),
        key=key,
        fmt=fmt,
    )


def _read_toml(path: Path) -> dict:
    if not path.is_file():
        raise ConfigError(f"找不到配置文件：{path}")
    if "tomllib" in globals():
        with path.open("rb") as file:
            return tomllib.load(file)
    return toml.load(path)


def _resolve(value: str, base: Path) -> Path:
    candidate = Path(value).expanduser()
    return candidate if candidate.is_absolute() else (base / candidate).resolve()
