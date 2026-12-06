"""按 F9 给录屏打点，之后把每个点导出成截图或前 30 秒片段。"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta

import keyboard

from small_tools import get_all_suffixs_files, show_prompt_with_audio

try:
    import tomllib

    def load_toml(path: str) -> dict:
        with open(path, "rb") as file:
            return tomllib.load(file)

except ModuleNotFoundError:  # Python 3.10 及更早
    import toml

    def load_toml(path: str) -> dict:
        return toml.load(path)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.toml")
SOUND_PATH = os.path.join(BASE_DIR, "sound", "5c88.mp3")
MARKER_FILE = "screen_record_data.csv"

PIC = "pic"
VID = "vid"
TAP_THRESHOLD = 0.25
HOLD_LIMIT = 0.5
POLL_SECONDS = 0.01
CLIP_SECONDS = 30.0


@dataclass(frozen=True)
class Marker:
    """一次按键打点。"""

    at: datetime
    kind: str


@dataclass(frozen=True)
class Recording:
    """录屏目录里的一个视频。"""

    path: str
    start: datetime
    duration: float

    def end(self) -> datetime:
        return self.start + timedelta(seconds=self.duration)

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment <= self.end()


class MediaError(RuntimeError):
    """ffmpeg 或 ffprobe 执行失败。"""


def warn(message: str) -> None:
    print(f"[警告] {message}", file=sys.stderr)


def read_markers(path: str, fmt: str) -> list[Marker]:
    """读取标记文件。文件不存在时返回空列表。"""
    if not os.path.exists(path):
        return []

    markers = []
    with open(path, newline="", encoding="utf-8") as file:
        for line_no, row in enumerate(csv.reader(file), start=1):
            if not row:
                continue
            if len(row) != 2:
                warn(f"{path} 第 {line_no} 行不是两列，已跳过")
                continue
            try:
                at = datetime.strptime(row[0].strip(), fmt)
            except ValueError:
                warn(f"{path} 第 {line_no} 行的时间无法解析，已跳过")
                continue
            kind = row[1].strip()
            if kind not in (PIC, VID):
                warn(f"{path} 第 {line_no} 行的类型 {kind!r} 不认识，已跳过")
                continue
            markers.append(Marker(at, kind))
    return markers


def append_marker(path: str, marker: Marker, fmt: str) -> None:
    """把一条标记追加到文件末尾。"""
    with open(path, "a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow([marker.at.strftime(fmt), marker.kind])


def write_markers(path: str, markers: list[Marker], fmt: str) -> None:
    """用给定标记覆盖写入文件。"""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        for marker in markers:
            writer.writerow([marker.at.strftime(fmt), marker.kind])


def probe_duration(path: str) -> float | None:
    """读取视频时长。失败时返回 None。"""
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        warn(f"读取时长失败：{path}：{last_lines(result.stderr)}")
        return None
    try:
        return float(result.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        warn(f"读取时长失败：{path}：返回内容不是数字")
        return None


def scan_recordings(folder: str, fmt: str) -> list[Recording]:
    """扫描录屏目录。无法解析文件名或时长的视频会被跳过。"""
    if not os.path.isdir(folder):
        warn(f"录屏目录不存在：{folder}")
        return []

    names, paths = get_all_suffixs_files(folder, ["mp4"])
    recordings = []
    for name, path in zip(names, paths):
        stem = os.path.splitext(name)[0]
        try:
            start = datetime.strptime(stem, fmt)
        except ValueError:
            warn(f"文件名不是时间戳，已跳过：{name}")
            continue
        duration = probe_duration(path)
        if duration is None:
            continue
        recordings.append(Recording(path, start, duration))
    recordings.sort(key=lambda item: item.start)
    return recordings


def find_recording(recordings: list[Recording], at: datetime) -> Recording | None:
    """找出包含该时刻的视频。"""
    for recording in recordings:
        if recording.contains(at):
            return recording
    return None


def last_lines(text: str, count: int = 3) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return " | ".join(lines[-count:]) if lines else "无输出"


def run_ffmpeg(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise MediaError(last_lines(result.stderr) + f"（退出码 {result.returncode}）")


def extract_frame(source: str, second: float, output: str) -> None:
    """截取 `source` 在 `second` 处的一帧。"""
    run_ffmpeg(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{second:.3f}",
            "-i",
            source,
            "-frames:v",
            "1",
            output,
        ]
    )


def cut_clip(source: str, begin: float, end: float, output: str) -> None:
    """把 `source` 的 `begin` 到 `end` 剪出来。"""
    if end <= begin:
        raise MediaError(f"结束时间 {end:.3f}s 不大于开始时间 {begin:.3f}s")
    run_ffmpeg(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{begin:.3f}",
            "-i",
            source,
            "-t",
            f"{end - begin:.3f}",
            "-c:v",
            "h264_nvenc",
            "-b:v",
            "7M",
            "-preset",
            "slow",
            "-crf",
            "20",
            "-c:a",
            "copy",
            "-map",
            "0",
            output,
        ]
    )


def output_name(marker: Marker, fmt: str) -> str:
    suffix = ".png" if marker.kind == PIC else ".mp4"
    return marker.at.strftime(fmt) + suffix


def start_record(album: str, key: str, fmt: str, sound: str) -> None:
    """等待按键，把每一次按键记进标记文件。"""
    mark_path = os.path.join(album, MARKER_FILE)
    print("已准备好记录")
    print("点按", key, "键开始截屏")
    print(f"长按 {key} 键开始记录过去{CLIP_SECONDS:g}秒")
    try:
        while True:
            keyboard.wait(key)
            pressed_at = time.time()
            while keyboard.is_pressed(key) and time.time() - pressed_at < HOLD_LIMIT:
                time.sleep(POLL_SECONDS)
            held = time.time() - pressed_at

            if held < TAP_THRESHOLD:
                show_prompt_with_audio("已截图", sound)
                kind = PIC
            else:
                show_prompt_with_audio("已录屏", sound)
                kind = VID

            marker = Marker(datetime.fromtimestamp(pressed_at), kind)
            append_marker(mark_path, marker, fmt)
            print("已记录", marker.at.strftime(fmt), kind)
    except KeyboardInterrupt:
        print("记录按键进程终止")


def export_record(album: str, recording_folder: str, fmt: str) -> int:
    """把标记导出成截图和片段。返回失败个数。"""
    mark_path = os.path.join(album, MARKER_FILE)
    markers = read_markers(mark_path, fmt)
    if not markers:
        print("没有待导出的标记")
        return 0

    recordings = scan_recordings(recording_folder, fmt)
    existing_names, _ = get_all_suffixs_files(album, ["mp4", "png"])
    existing = set(existing_names)

    remaining = []
    exported = 0
    failed = 0
    for marker in markers:
        name = output_name(marker, fmt)
        output_path = os.path.join(album, name)

        if name in existing:
            print("文件夹中已经存在：", name)
            continue

        recording = find_recording(recordings, marker.at)
        if recording is None:
            print("没有找到可剪辑的视频：", name)
            remaining.append(marker)
            continue

        offset = (marker.at - recording.start).total_seconds()
        try:
            print(f"导出 {name} <- {os.path.basename(recording.path)} 第 {offset:.3f}s")
            if marker.kind == PIC:
                extract_frame(recording.path, offset, output_path)
            else:
                begin = max(offset - CLIP_SECONDS, 0.0)
                cut_clip(recording.path, begin, offset, output_path)
        except MediaError as error:
            print("导出失败：", name, error, file=sys.stderr)
            if os.path.exists(output_path):
                os.remove(output_path)
            remaining.append(marker)
            failed += 1
            continue

        existing.add(name)
        exported += 1

    write_markers(mark_path, remaining, fmt)
    print(f"导出 {exported} 个，失败 {failed} 个，保留 {len(remaining)} 条标记")
    return failed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="按热键给录屏打点并导出片段")
    parser.add_argument("-r", "--record", action=argparse.BooleanOptionalAction, help="开始记录按键")
    parser.add_argument("-c", "--cut", action=argparse.BooleanOptionalAction, help="导出已记录的标记")
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = load_toml(SETTINGS_PATH)

    album = settings["GAME_ALBUM"]
    recording_folder = settings["GAME_RECORDING_FOLDER"]
    key = settings["KEY"]
    fmt = settings["FORMAT"]

    os.makedirs(album, exist_ok=True)

    if args.cut:
        return 1 if export_record(album, recording_folder, fmt) else 0
    if args.record:
        start_record(album, key, fmt, SOUND_PATH)
        return 0
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
