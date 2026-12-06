# Mark and Cut

录制时按热键打点，之后把每个点导出成截图或一段视频。

## 工作方式

工具不读录屏软件的数据，只按文件名解析视频的开始时间。文件名格式由 `settings.toml` 的 `FORMAT` 指定。有了开始时间，就能算出按键时刻在视频中的位置。

- 短按：截取那一帧，存成 `.png`。
- 长按：保留按键之前的 30 秒，存成 `.mp4`。

标记存在素材库的 `screen_record_data.csv` 里。导出成功的标记会被删除。导出失败的标记会保留，下次重试。

## 快速开始

1. 装 Python 3.11 或更新版本，以及 ffmpeg。`ffmpeg`、`ffprobe`、`ffplay` 三个命令都要在 PATH 上。

2. （可选）建虚拟环境。工具只用标准库，不需要装第三方包。

   ```
   python -m venv .venv
   ```

3. 改 `settings.toml`。

4. 双击 `scripts\record.bat` 开始记录。

5. 双击 `scripts\export.bat` 导出。

## 启动方式

三种入口，选一种。

- 双击 `scripts\record.bat`：窗口开着就一直在监听。关闭窗口或按 Ctrl+C 停止。
- 双击 `scripts\export.bat`：导完窗口停住，确认结果再关。
- 桌面快捷方式：执行一次下面的命令。

  ```
  powershell -ExecutionPolicy Bypass -File scripts\install-shortcuts.ps1
  ```

  加 `-Export` 生成导出快捷方式。加 `-Where Startup` 放到开机自启目录。

命令行写法仍然可用，调试时更方便：

```
python main.py --record
python main.py --cut
```

两点注意：

- 只开一个记录窗口。开两个会重复打点。
- 目标程序以管理员身份运行时，键盘钩子收不到按键。右键快捷方式，选「属性」→「高级」→ 勾选「以管理员身份运行」。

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

Python：3.11 或更新版本，只用标准库。

## 注意

- 按键状态是查询出来的，不装全局钩子，不需要管理员权限。
- `KEY` 支持 `f1`–`f24`、`a`–`z`、`0`–`9`、`numpad0`–`numpad9`、`space`、`enter`、`esc`、`tab`、`backspace`、方向键、`insert`、`delete`、`home`、`end`、`pageup`、`pagedown`。写错会在启动时报错。
- `encoder.mode` 为 `auto` 时，按 nvenc、qsv、x264 的顺序挑第一个能用的编码器。
- `FORMAT` 必须能写出合法文件名。含 `:`、`/` 这类字符的格式会在启动时被拒绝。
- 解析不了的行不会被删掉。导出后它们原样留在 `screen_record_data.csv` 里。
- 退出码：`0` 正常，`1` 有导出失败，`2` 无法启动（配置错误、缺少 ffmpeg、没有可用编码器）。
