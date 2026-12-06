# 本脚本有两个功能【记录时间】【剪辑前30s】
# 本脚本执行时，会一直等待按键输入
# 当按下`F9`时，会记录当前时间
# 另一个功能为预览范围


import os
from time import time
from math import floor
import argparse

import toml
import pandas as pd
import keyboard
from multipledispatch import dispatch

from small_tools import (
    get_all_suffixs_files,
    time_string_to_time_stamp,
    time_stamp_to_time_string,
    get_duration,
    show_prompt_with_audio
)


def start_record(root):
    """
    开始记录， 音量大于cri_dB_start即触发
    默认在录屏软件开始运行时间: `delay_to_OBS`时触发
    """
    # Load or Generate a marker file.
    mark_path = os.path.join(root, "screen_record_data.csv")
    if os.path.exists(mark_path):
        df = pd.read_csv(mark_path, names=["time", "type"], index_col=False)
    else:
        df = pd.DataFrame()

    print("已准备好记录")
    print("点按", KEY, "键开始截屏")
    print("长按", KEY, "键开始记录过去30秒")
    while True:
        try:
            keyboard.wait(KEY)
            start_time = time()
            while keyboard.is_pressed(KEY):
                # 等待按下
                if time() - start_time >= 0.5:
                    break
            end_time = time()
            duration = end_time - start_time

            if duration < 0.25:
                show_prompt_with_audio("已截图", "./sound/5c88.mp3")
                record_type = "pic"
            else:
                show_prompt_with_audio("已录屏", "./sound/5c88.mp3")
                record_type = "vid"

            df.loc[len(df), :] = {
                "time": time_stamp_to_time_string(start_time, FORMAT),
                "type": record_type
            }
            # Save marker file.
            print(df)
            df.to_csv(mark_path, index=False, header=False)
        except KeyboardInterrupt:
            print("记录按键进程终止!")
            exit()


def export_record(game_record_folder, root):
    # Load data of record videos
    df_recording = pd.DataFrame(columns=["record_video_name", "start", "end"])
    rec_names, abs_paths = get_all_suffixs_files(
        game_record_folder,
        ["mp4"]
    )
    for rec_name, abs_path in zip(rec_names, abs_paths):
        duration = get_duration(abs_path)
        start_stamp = time_string_to_time_stamp(
            rec_name.split(".")[0],
            FORMAT
        )
        df_recording.loc[len(df_recording), :] = {
            "record_video_name": rec_name,
            "start": rec_name.split(".")[0],
            "end": time_stamp_to_time_string(
                start_stamp + floor(duration),
                FORMAT
            )
        }
    # Load data of markers
    df_mark = pd.read_csv(
        os.path.join(root, "screen_record_data.csv"),
        names=["time", "type"],
        index_col=False
    )
    df_mark["exported"] = False
    for i in range(len(df_mark)):
        if df_mark.loc[i, "type"] == "pic":
            df_mark.loc[i, "export_name"] = df_mark.loc[i, "time"] + ".png"
        else:
            df_mark.loc[i, "export_name"] = df_mark.loc[i, "time"] + ".mp4"
    output_names, _ = get_all_suffixs_files(root, ["mp4", "png"])

    for i in range(len(df_mark)):
        output_name = df_mark.at[i, "export_name"]
        is_pic = df_mark.at[i, "type"] == "pic"
        if output_name in output_names:
            print("文件夹中已经存在：", output_name)
            continue
        start_mark = df_mark.at[i, "time"]
        # Find which video each marker in
        for j in range(len(df_recording)):
            print(df_recording)
            print(df_mark)
            start_rec = df_recording.at[j, "start"]
            end_rec = df_recording.at[j, "end"]
            is_mark_in_this_rec = start_rec <= start_mark <= end_rec
            abs_input_path = os.path.join(
                game_record_folder,
                df_recording.at[j, "record_video_name"]
            )
            abs_output_path = os.path.join(
                root, df_mark.at[i, "export_name"]
            )
            if is_mark_in_this_rec and is_pic:
                print(">>> 即将导出图片...")
                print(f">>>     {abs_input_path} --> {abs_output_path}")
                t = time()
                t0 = time_string_to_time_stamp(
                    df_recording.at[j, "start"], FORMAT
                )
                t1 = time_string_to_time_stamp(
                    df_mark.at[i, "time"], FORMAT
                )
                screen_shot(abs_input_path, t1 - t0, abs_output_path)
                print(">>> 导出成功，耗时{}s.".format(time()-t))
                df_mark.at[i, "exported"] = True
                break
            elif is_mark_in_this_rec:
                print(">>> 即将导出视频...")
                print(f">>>     {abs_input_path} --> {abs_output_path}")
                t = time()
                t0 = time_string_to_time_stamp(
                    df_recording.at[j, "start"],
                    FORMAT
                )
                t2 = time_string_to_time_stamp(df_mark.at[i, "time"], FORMAT)
                t1 = max(t2 - 30, t0)
                screen_record(abs_input_path, t1-t0, t2-t0, abs_output_path)
                print(">>> 导出成功，耗时{}s.".format(time()-t))
                df_mark.at[i, "exported"] = True
                break
            else:
                print("没有找到可以剪辑的视频")
    # Re-save marker data
    df_mark = df_mark[df_mark["exported"] == False]
    df_mark = df_mark.loc[:, ["time", "type"]]
    df_mark.to_csv(
        os.path.join(root, "screen_record_data.csv"),
        index=False,
        header=False
    )


@dispatch(str, float, str)
def screen_shot(abs_video_path: str, second_in_video: float, abs_output_path: str):
    cmd_text = f'ffmpeg -loglevel quiet -y -i "{abs_video_path}" -ss {second_in_video} -vframes 1 "{abs_output_path}"'
    os.system(cmd_text)


@dispatch(str, float, float, str)
def screen_record(abs_video_path: str, t1: float, t2: float, abs_output_path: str):
    """视频剪辑`abs_video_path`的`t1`到`t2`范围，保存到`abs_output_path`

    Args:
        abs_video_path (str): 原视频的绝对路径
        t1 (float): 片段的起始时间
        t2 (float): 片段的结束时间
        abs_output_path (str): 输出视频绝对路径
    """
    cmd_text = f'ffmpeg -loglevel quiet -hwaccel cuvid -c:v h264_cuvid -i "{abs_video_path}" -ss {t1} -to {t2} -c:v h264_nvenc -b:v 7M -preset slow -crf 20  -c:a copy -map 0 "{abs_output_path}"'
    os.system(cmd_text)


if __name__ == "__main__":
    SETTINGS = toml.load("settings.toml")
    GAME_ALBUM = SETTINGS["GAME_ALBUM"]
    GAME_RECORDING_FOLDER = SETTINGS["GAME_RECORDING_FOLDER"]
    KEY = SETTINGS["KEY"]
    FORMAT = SETTINGS["FORMAT"]

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-c",
        "--cut",
        help="Cut",
        action=argparse.BooleanOptionalAction
    )
    parser.add_argument(
        "-r",
        "--record",
        help="Record",
        action=argparse.BooleanOptionalAction
    )
    args = parser.parse_args()

    if args.cut:
        export_record(GAME_RECORDING_FOLDER, GAME_ALBUM)
    if args.record:
        start_record(GAME_ALBUM)
