"""命令行入口与两个流程：记录、导出。"""

from __future__ import annotations

import argparse
import queue
import sys
import time
import tkinter as tk
from pathlib import Path

import keyboard

from . import markers, recordings
from .config import Config, ConfigError, load_config
from .gesture import Gesture
from .markers import Kind
from .media import Media, MediaError
from .prompt import Prompter

POLL_SECONDS = 0.02


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="按热键给录屏打点并导出片段")
    parser.add_argument("-r", "--record", action=argparse.BooleanOptionalAction, help="开始记录按键")
    parser.add_argument("-c", "--cut", action=argparse.BooleanOptionalAction, help="导出已记录的标记")
    parser.add_argument("-s", "--settings", type=Path, default=None, help="settings.toml 路径")
    return parser


def export(config: Config) -> int:
    """导出所有待处理的标记。返回失败个数。"""
    media = Media(config.encoder)
    media.prepare()

    todo = markers.read(config.marker_file, config.naming, on_warn=warn)
    if not todo:
        print("没有待导出的标记")
        return 0

    sources = recordings.scan(config.recordings, config.naming, on_warn=warn)
    existing = {entry.name for entry in config.album.iterdir()} if config.album.is_dir() else set()

    remaining: list[markers.Marker] = []
    exported = failures = 0
    for marker in todo:
        name = marker.file_name(config.naming)
        target = config.album / name

        if name in existing:
            print("文件夹中已经存在：", name)
            continue

        source = recordings.find(sources, marker.at)
        if source is None:
            print("没有找到可剪辑的视频：", name)
            remaining.append(marker)
            continue

        offset = (marker.at - source.start).total_seconds()
        try:
            print(f"导出 {name} <- {source.path.name} 第 {offset:.3f}s")
            if marker.kind is Kind.PIC:
                media.frame_at(source.path, offset, target)
            else:
                begin = max(offset - config.clip_seconds, 0.0)
                media.clip(source.path, begin, offset, target)
        except MediaError as error:
            print("导出失败：", name, error, file=sys.stderr)
            target.unlink(missing_ok=True)
            remaining.append(marker)
            failures += 1
            continue

        existing.add(name)
        exported += 1

    markers.write(config.marker_file, remaining, config.naming)
    print(f"导出 {exported} 个，失败 {failures} 个，保留 {len(remaining)} 条标记")
    return failures


def record(config: Config) -> int:
    """等待按键，把每一次按键记进标记文件。"""
    root = tk.Tk()
    root.withdraw()
    prompter = Prompter(root, config.prompt_sound, config.prompt_ms)
    gesture = Gesture(config.tap_threshold, config.hold_limit)

    events: queue.Queue[tuple[str, float]] = queue.Queue()
    keyboard.on_press_key(config.key, lambda _event: events.put(("press", time.time())))
    keyboard.on_release_key(config.key, lambda _event: events.put(("release", time.time())))

    timer_id: str | None = None

    def emit(marker: markers.Marker | None) -> None:
        if marker is None:
            return
        prompter.show(f"已{marker.kind.label}")
        markers.append(config.marker_file, marker, config.naming)
        print("已记录", config.naming.format(marker.at), marker.kind.value)

    def on_timeout() -> None:
        nonlocal timer_id
        timer_id = None
        emit(gesture.timeout(time.time()))

    def handle(kind: str, moment: float) -> None:
        nonlocal timer_id
        if kind == "press":
            if gesture.press(moment):
                timer_id = root.after(int(config.hold_limit * 1000), on_timeout)
            return
        if timer_id is not None:
            root.after_cancel(timer_id)
            timer_id = None
        emit(gesture.release(moment))

    print("已准备好记录")
    print("点按", config.key, "键开始截屏")
    print(f"长按 {config.key} 键开始记录过去{config.clip_seconds:g}秒")

    try:
        while True:
            root.update()
            while True:
                try:
                    kind, moment = events.get_nowait()
                except queue.Empty:
                    break
                handle(kind, moment)
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print("记录按键进程终止")
        return 0
    finally:
        keyboard.unhook_all()
        root.destroy()


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.cut and not args.record:
        build_parser().print_help()
        return 0

    try:
        config = load_config(args.settings)
    except ConfigError as error:
        print(error, file=sys.stderr)
        return 2

    config.album.mkdir(parents=True, exist_ok=True)

    if args.cut:
        try:
            return 1 if export(config) else 0
        except MediaError as error:
            print(error, file=sys.stderr)
            return 2
    return record(config)


def warn(message: str) -> None:
    print(f"[警告] {message}", file=sys.stderr)
