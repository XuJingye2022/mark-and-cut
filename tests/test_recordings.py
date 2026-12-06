from datetime import datetime, timedelta
from pathlib import Path

import pytest

from mark_and_cut import recordings
from mark_and_cut.media import MediaError

FMT = "%Y-%m-%d-%H-%M-%S"
START = datetime(2026, 1, 2, 10, 0, 0)


def make_recording(name: str, start: datetime, duration: float) -> recordings.Recording:
    return recordings.Recording(Path(name), start, duration)


def test_contains_includes_both_ends():
    recording = make_recording("a.mp4", START, 10)

    assert recording.contains(START)
    assert recording.contains(START + timedelta(seconds=10))
    assert not recording.contains(START - timedelta(seconds=1))
    assert not recording.contains(START + timedelta(seconds=10.5))


def test_find_returns_first_matching_recording():
    first = make_recording("a.mp4", START, 10)
    second = make_recording("b.mp4", START + timedelta(seconds=20), 10)

    assert recordings.find([first, second], START + timedelta(seconds=5)) is first
    assert recordings.find([first, second], START + timedelta(seconds=25)) is second
    assert recordings.find([first, second], START + timedelta(seconds=15)) is None


def test_scan_skips_names_that_are_not_timestamps(tmp_path, monkeypatch):
    (tmp_path / "2026-01-02-10-00-00.mp4").write_bytes(b"x")
    (tmp_path / "notes.mp4").write_bytes(b"x")
    (tmp_path / "readme.txt").write_text("x", encoding="utf-8")
    monkeypatch.setattr(recordings, "probe_duration", lambda path: 5.0)

    warnings = []
    found = recordings.scan(tmp_path, FMT, on_warn=warnings.append)

    assert [entry.path.name for entry in found] == ["2026-01-02-10-00-00.mp4"]
    assert any("notes.mp4" in message for message in warnings)


def test_scan_skips_videos_that_cannot_be_probed(tmp_path, monkeypatch):
    (tmp_path / "2026-01-02-10-00-00.mp4").write_bytes(b"x")

    def broken(path):
        raise MediaError(f"读取时长失败：{path}")

    monkeypatch.setattr(recordings, "probe_duration", broken)

    warnings = []
    found = recordings.scan(tmp_path, FMT, on_warn=warnings.append)

    assert found == []
    assert len(warnings) == 1


def test_scan_missing_folder_warns_and_returns_empty(tmp_path):
    warnings = []
    found = recordings.scan(tmp_path / "missing", FMT, on_warn=warnings.append)

    assert found == []
    assert warnings


def test_scan_sorts_by_start_time(tmp_path, monkeypatch):
    (tmp_path / "2026-01-02-10-00-10.mp4").write_bytes(b"x")
    (tmp_path / "2026-01-02-10-00-00.mp4").write_bytes(b"x")
    monkeypatch.setattr(recordings, "probe_duration", lambda path: 1.0)

    found = recordings.scan(tmp_path, FMT, on_warn=lambda message: None)

    assert [entry.start for entry in found] == sorted(entry.start for entry in found)
