# 获取图片和视频的属性
import ffmpeg
import json, subprocess

def get_duration(abspath):
    """
    获取`.mp4`视频文件的时长
    """
    try:
        probe = ffmpeg.probe(abspath)
        duration = float(probe['format']['duration'])
        return duration
    except ffmpeg.Error as e:
        print('Error occurred while probing the video file:', e)
        return None