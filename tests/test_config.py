from pathlib import Path

import pytest

from mark_and_cut.config import ConfigError, load_config

FMT = "%Y-%m-%d-%H-%M-%S"


def write_settings(tmp_path: Path, extra: str = "", album: str = "album") -> Path:
    path = tmp_path / "settings.toml"
    path.write_text(
        "\n".join(
            [
                f'GAME_ALBUM = "{album}"',
                'GAME_RECORDING_FOLDER = "recs"',
                'KEY = "f9"',
                f'FORMAT = "{FMT}"',
            ]
        )
        + "\n"
        + extra,
        encoding="utf-8",
    )
    return path


def test_minimal_file_uses_defaults(tmp_path):
    config = load_config(write_settings(tmp_path))

    assert config.album == (tmp_path / "album").resolve()
    assert config.recordings == (tmp_path / "recs").resolve()
    assert config.key == "f9"
    assert config.fmt == FMT
    assert config.clip_seconds == 30.0
    assert config.tap_threshold == 0.25
    assert config.hold_limit == 0.5
    assert config.encoder == "auto"
    assert config.prompt_ms == 2000
    assert config.marker_file.name == "screen_record_data.csv"


def test_sections_override_defaults(tmp_path):
    extra = (
        "\n[clip]\nseconds = 12.5\n"
        "\n[hold]\ntap_threshold = 0.4\nlimit = 1.0\n"
        '\n[encoder]\nmode = "x264"\n'
        '\n[prompt]\nduration_ms = 800\nsound = ""\n'
    )

    config = load_config(write_settings(tmp_path, extra))

    assert config.clip_seconds == 12.5
    assert config.tap_threshold == 0.4
    assert config.hold_limit == 1.0
    assert config.encoder == "x264"
    assert config.prompt_ms == 800
    assert config.prompt_sound is None


def test_relative_paths_resolve_against_settings_directory(tmp_path):
    config = load_config(write_settings(tmp_path, album="sub/album"))

    assert config.album == (tmp_path / "sub" / "album").resolve()


def test_absolute_path_is_kept(tmp_path):
    target = tmp_path / "elsewhere" / "album"

    config = load_config(write_settings(tmp_path, album=target.as_posix()))

    assert config.album == target.resolve()


def test_missing_keys_raise_with_their_names(tmp_path):
    path = tmp_path / "settings.toml"
    path.write_text('KEY = "f9"\n', encoding="utf-8")

    with pytest.raises(ConfigError) as error:
        load_config(path)

    for name in ("GAME_ALBUM", "GAME_RECORDING_FOLDER", "FORMAT"):
        assert name in str(error.value)


def test_missing_file_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "missing.toml")


def test_tap_threshold_above_hold_limit_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_config(write_settings(tmp_path, "\n[hold]\ntap_threshold = 3.0\nlimit = 0.5\n"))


def test_unknown_encoder_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_config(write_settings(tmp_path, '\n[encoder]\nmode = "magic"\n'))


def test_non_numeric_clip_seconds_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_config(write_settings(tmp_path, '\n[clip]\nseconds = "long"\n'))


def test_file_with_bom_is_accepted(tmp_path):
    path = write_settings(tmp_path)
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())

    config = load_config(path)

    assert config.key == "f9"


def test_broken_toml_raises_config_error(tmp_path):
    path = tmp_path / "settings.toml"
    path.write_text("GAME_ALBUM = \n", encoding="utf-8")

    with pytest.raises(ConfigError):
        load_config(path)
