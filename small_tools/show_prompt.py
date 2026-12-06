from tkinter import Tk, Label
import subprocess

def show_prompt(text):
    # 创建一个无边框的顶级窗口
    window = Tk()
    window.overrideredirect(True)  # 去除窗口边框
    window.attributes("-alpha", 0.5)  # 设置窗口透明度
    window.attributes("-topmost", True)  # 窗口置顶

    # 在窗口中添加一个标签
    label = Label(window, text=text, font=("华文中宋", 20))
    label.place(relx=0.5, rely=0.5, anchor="center")

    # 设置窗口的初始位置和步长
    x = -100
    y = 50
    step = 20
    # 定义滑入函数
    def slide_in():
        nonlocal x, step
        x += step
        window.geometry(f"120x60+{x}+{y}")
        if x < 10:
            # 根据位置变化量进行简单减速
            step = step - 1
            window.after(10, slide_in)
    # 调用滑入函数
    slide_in()
    # 设置定时器，在2秒后关闭窗口
    window.after(2000, window.destroy)
    # 进入主事件循环
    window.mainloop()

def show_prompt_with_audio(text, audio_file):
    # 使用ffplay命令播放音频文件
    subprocess.Popen(["ffplay", "-loglevel", "quiet", "-nodisp", "-autoexit", audio_file])

    # 创建一个无边框的顶级窗口
    window = Tk()
    window.overrideredirect(True)  # 去除窗口边框
    window.attributes("-alpha", 0.5)  # 设置窗口透明度
    window.attributes("-topmost", True)  # 窗口置顶

    # 在窗口中添加一个标签
    label = Label(window, text=text, font=("华文中宋", 20))
    label.place(relx=0.5, rely=0.5, anchor="center")

    # 设置窗口的初始位置和步长
    x = -200
    y = 50
    step = 40
    # 定义滑入函数
    def slide_in():
        nonlocal x, step
        x += step
        window.geometry(f"120x60+{x}+{y}")
        if x < 15:
            # 根据位置变化量进行简单减速
            step = step - 1
            window.after(50, slide_in)
    # 调用滑入函数
    slide_in()
    # 设置定时器，在音频文件的时长后关闭窗口
    window.after(2000, window.destroy)
    # 进入主事件循环
    window.mainloop()