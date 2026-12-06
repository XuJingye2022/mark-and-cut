# Mark and Cut

录制时按热键打点，之后把每个点导出成截图或一段视频。

## 工作方式

工具不读录屏软件的数据，只按文件名解析视频的开始时间。文件名格式由 `settings.toml` 的 `FORMAT` 指定。有了开始时间，就能算出按键时刻在视频中的位置。

- 短按：截取那一帧，存成 `.png`。
- 长按：保留按键之前的 30 秒，存成 `.mp4`。

标记存在素材库的 `screen_record_data.csv` 里。导出成功的标记会被删除。导出失败的标记会保留，下次重试。

## 快速开始

1. 装 Python 3.11 或更新版本，以及 ffmpeg。`ffmpeg`、`ffprobe`、`ffplay` 三个命令都要在 PATH 上。

2. 建虚拟环境并装依赖。

   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. 改 `settings.toml`。

4. 开始记录。

   ```
   python main.py --record
   ```

5. 录完导出。

   ```
   python main.py --cut
   ```

## 参数说明

| 键 | 含义 |
|---|---|
| `GAME_ALBUM` | 素材库目录，截图和片段存这里 |
| `GAME_RECORDING_FOLDER` | 录屏目录 |
| `KEY` | 触发键，例如 `f9` |
| `FORMAT` | 视频文件名的时间格式，默认 `%Y-%m-%d-%H-%M-%S` |
| `[clip] seconds` | 长按保留的秒数，默认 30 |
| `[hold] tap_threshold` | 小于它算短按，默认 0.25 秒 |
| `[hold] limit` | 按住多久确定是长按，默认 0.5 秒 |
| `[encoder] mode` | `auto`、`nvenc`、`qsv`、`x264`，默认 `auto` |
| `[prompt] duration_ms` | 提示框停留时长，默认 2000 毫秒 |
| `[prompt] sound` | 提示音路径，留空则不播 |

相对路径以 `settings.toml` 所在目录为基准。

## 依赖

外部依赖：`ffmpeg`。

Python 依赖：`keyboard`。

开发依赖：`pytest`。

## 测试

```
pip install -r requirements-dev.txt
pytest
```

## 注意

- `keyboard` 在部分 Windows 环境需要管理员权限。没有权限时收不到按键。
- `encoder.mode` 为 `auto` 时，按 nvenc、qsv、x264 的顺序挑第一个能用的编码器。
