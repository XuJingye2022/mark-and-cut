"""读取 settings.toml、解析路径并校验。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .naming import Naming

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 及更早
    import toml  # type: ignore[no-redef]

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_PATH = BASE_DIR / "settings.toml"
DEFAULT_SOUND = BASE_DIR / "sound" / "5c88.mp3"

REQUIRED_KEYS = ("GAME_ALBUM", "GAME_RECORDING_FOLDER", "KEY", "FORMAT")
ENCODER_MODES = ("auto", "nvenc", "qsv", "x264")


class ConfigError(RuntimeError):
    """配置文件缺失或内容不合法。"""


@dataclass(frozen=True)
class Config:
    """一次运行需要的全部配置。"""

    album: Path
    recordings: Path
    key: str
    naming: Naming
    clip_seconds: float = 30.0
    tap_threshold: float = 0.25
    hold_limit: float = 0.5
    encoder: str = "auto"
    prompt_sound: Path | None = DEFAULT_SOUND
    prompt_ms: int = 2000

    @property
    def marker_file(self) -> Path:
        return self.album / "screen_record_data.csv"


def load_config(path: Path | None = None) -> Config:
    """读取配置文件。相对路径以配置文件所在目录为基准。"""
    settings_path = Path(path or DEFAULT_SETTINGS_PATH).resolve()
    return parse_config(_read_toml(settings_path), settings_path.parent, settings_path)


def parse_config(raw: dict, base: Path, source: Path) -> Config:
    """把已读入的配置表解析成 Config。不碰文件系统。"""
    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ConfigError(f"{source} 缺少配置项：{', '.join(missing)}")

    key = str(raw["KEY"]).strip()
    if not key:
        raise ConfigError("KEY 不能为空")

    try:
        naming = Naming.parse(raw["FORMAT"])
    except ValueError as error:
        raise ConfigError(str(error)) from error

    clip = _section(raw, "clip")
    hold = _section(raw, "hold")
    encoder = _section(raw, "encoder")
    prompt = _section(raw, "prompt")

    clip_seconds = _number(clip, "seconds", 30.0, "clip")
    tap_threshold = _number(hold, "tap_threshold", 0.25, "hold")
    hold_limit = _number(hold, "limit", 0.5, "hold")
    prompt_ms = int(_number(prompt, "duration_ms", 2000, "prompt"))
    mode = str(encoder.get("mode", "auto")).strip().lower()

    if clip_seconds <= 0:
        raise ConfigError("clip.seconds 必须大于 0")
    if hold_limit <= 0:
        raise ConfigError("hold.limit 必须大于 0")
    if not 0 < tap_threshold <= hold_limit:
        raise ConfigError("hold.tap_threshold 必须大于 0 且不大于 hold.limit")
    if prompt_ms <= 0:
        raise ConfigError("prompt.duration_ms 必须大于 0")
    if mode not in ENCODER_MODES:
        raise ConfigError(f"encoder.mode 只能是 {'、'.join(ENCODER_MODES)}，现在是 {mode!r}")

    sound = str(prompt.get("sound", DEFAULT_SOUND)).strip()

    return Config(
        album=_resolve(str(raw["GAME_ALBUM"]), base),
        recordings=_resolve(str(raw["GAME_RECORDING_FOLDER"]), base),
        key=key,
        naming=naming,
        clip_seconds=clip_seconds,
        tap_threshold=tap_threshold,
        hold_limit=hold_limit,
        encoder=mode,
        prompt_sound=_resolve(sound, base) if sound else None,
        prompt_ms=prompt_ms,
    )


def _read_toml(path: Path) -> dict:
    if not path.is_file():
        raise ConfigError(f"找不到配置文件：{path}")
    # utf-8-sig 去掉记事本写入的 BOM
    text = path.read_text(encoding="utf-8-sig")
    try:
        if "tomllib" in globals():
            return tomllib.loads(text)
        return toml.loads(text)
    except Exception as error:  # TOMLDecodeError 的基类在不同实现里不一致
        raise ConfigError(f"配置文件解析失败：{path}：{error}") from error


def _section(raw: dict, name: str) -> dict:
    value = raw.get(name, {})
    if not isinstance(value, dict):
        raise ConfigError(f"[{name}] 必须是一个表")
    return value


def _number(section: dict, key: str, default: float, label: str) -> float:
    value = section.get(key, default)
    try:
        return float(value)
    except (TypeError, ValueError) as error:
        raise ConfigError(f"[{label}] {key} 不是数字：{value!r}") from error


def _resolve(value: str, base: Path) -> Path:
    candidate = Path(value).expanduser()
    return (candidate if candidate.is_absolute() else base / candidate).resolve()
