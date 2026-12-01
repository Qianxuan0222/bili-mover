# -*- coding: utf-8 -*-
"""打包成单文件 exe：python build.py

产物：dist/B站音游搬运助手.exe（无控制台窗口，双击运行）
"""
import os
import shutil
import sys

import PyInstaller.__main__

ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    dist = os.path.join(ROOT, "dist")
    work = os.path.join(ROOT, ".work", "build")
    spec = os.path.join(ROOT, ".work")
    args = [
        os.path.join(ROOT, "app.py"),
        "--name", "B站音游搬运助手",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--distpath", dist,
        "--workpath", work,
        "--specpath", spec,
        "--collect-submodules", "bilibili_api",
        "--collect-data", "yt_dlp",
        "--exclude-module", "tkinter",
        "--exclude-module", "matplotlib",
        "--exclude-module", "numpy",
        "--exclude-module", "pandas",
        "--exclude-module", "PySide6.QtWebEngineCore",
        "--exclude-module", "PySide6.QtQml",
        "--exclude-module", "PySide6.QtQuick",
    ]
    icon = os.path.join(ROOT, "icon.ico")
    if os.path.exists(icon):
        args += ["--icon", icon, "--add-data", icon + os.pathsep + "."]
    PyInstaller.__main__.run(args)
    exe = os.path.join(dist, "B站音游搬运助手.exe")
    print("done:", exe, "exists=", os.path.exists(exe))
    if os.path.exists(exe):
        # 顺带把 exe 复制到项目根目录旁边，方便直接替换旧版
        target = os.path.join(ROOT, "B站音游搬运助手.new.exe")
        shutil.copy2(exe, target)
        print("copy:", target)


if __name__ == "__main__":
    main()
