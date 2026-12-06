# Mark and Cut OBS Video
## 功能

在OBS录屏时，按下`F9`健，记录当前时间：
* 短按截图
* 长按录屏

由于OBS（格式：默认带空格）的时间为它的创建时间，我们得以知道我们当时触发按键的时间在录屏中的位置。然后去录屏文件中做相应处理：
* 短按触发的，只会截取整秒数的那一帧；
* 长按触发的，会保留前面30s

## 参数说明
`GAME_ALBUM`: 类似switch相册，是大量玩游戏、积累素材的视频主播的素材库

`GAME_RECORDING_FOLDER`: OBS录屏文件夹

`KEY`: 用来触发的按键，注意按键要不冲突

## 依赖库
`ffmpeg`: 处理视频，获取视频信息

`toml`: 读取配置文件

`multipledispatch`: 多重分发函数

`keyboard`: 监听按键

`pandas`: 存储监听数据