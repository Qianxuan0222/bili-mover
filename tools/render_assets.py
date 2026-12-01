# -*- coding: utf-8 -*-
"""离屏渲染界面截图 + 生成 banner / 动图（全部演示数据，不含真实账号）。"""
import io
import os
import sys
import tempfile

SRC = r"D:\搬运工回家版\bili-mover-repo\src"
OUT = r"D:\搬运工回家版\bili-mover-repo\docs"
FONT = r"C:\Windows\Fonts\msyh.ttc"
sys.path.insert(0, SRC)
os.environ["QT_QPA_PLATFORM"] = "windows"

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])

import app as m  # noqa: E402
from mover import bili, config as cfgmod, records  # noqa: E402

tmp = tempfile.mkdtemp(prefix="bm_demo_")
cfgmod.ROOT = tmp
cfgmod.DATA_DIR = os.path.join(tmp, "data")
cfgmod.CONFIG_PATH = os.path.join(tmp, "config.json")
cfgmod.LOGIN_PATH = os.path.join(cfgmod.DATA_DIR, "login.json")
cfgmod.RECORDS_PATH = os.path.join(cfgmod.DATA_DIR, "records.json")
cfgmod.DOWNLOAD_DIR = os.path.join(cfgmod.DATA_DIR, "videos")


def make_cover(seed: str) -> bytes:
    w, h = 320, 180
    img = Image.new("RGB", (w, h), (18, 24, 38))
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(22 + 30 * k), int(30 + 40 * k), int(52 + 60 * k)))
    f = ImageFont.truetype(FONT, 64)
    d.text((w // 2, h // 2), seed[:2], font=f, fill=(255, 255, 255), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


bili.check_login = lambda cred: (True, "演示")
bili.load_credential = lambda: object()
records.load = lambda: {}
records.get = lambda vid: {}
m.fetch_image = lambda url, proxy="": make_cover(str(url)[-12:])

DEMO = [
    ("demo01", "「DEMO」8B SC ★12 PERFECT PLAY", "20261128", False),
    ("demo02", "「DEMO」4B SC ★15 ALL PERFECT", "20261127", False),
    ("demo03", "「DEMO」6B MX ★14 HARD JUDGE", "20261126", True),
    ("demo04", "「DEMO」8B SC ★13 99.98%", "20261125", False),
    ("demo05", "「DEMO」5B SC ★11 MAX COMBO", "20261124", True),
    ("demo06", "「DEMO」4B SC ★10 CLEAR", "20261122", False),
]

win = m.MainWindow()
win.resize(1500, 940)
win.chv_dates.update({v[0]: v[2] for v in DEMO})
for vid, title, day, handled in DEMO:
    win.chv_items[vid] = {"handled": handled}
    win._add_chv_row(vid, {
        "yt_id": vid, "title_orig": title, "url": f"https://youtu.be/{vid}",
        "handled": handled,
    })
for vid, *_ in DEMO:
    win._set_chv_thumb(vid, make_cover(vid))
win.tabs.setCurrentIndex(3)
win.log("已连接 B 站（演示账号）", "ok")
win.log("拉取频道视频（全部视频）…", "step")
win.log("共 6 条，已搬运 2 条，待搬运 4 条", "ok")
win.log("B 站限制上传时自动暂停 300 秒后重试本条", "warn")
win.move(-3000, 0)
win.show()
app.processEvents()
os.makedirs(OUT, exist_ok=True)
win.grab().save(os.path.join(OUT, "screenshot-channel.png"))

for vid, title, *_r in DEMO[:3]:
    win.add_to_queue({"yt_id": vid, "title_orig": title,
                      "url": f"https://youtu.be/{vid}", "name": "示例作者",
                      "title_cn": title, "channel": "示例频道"})
for vid, *_ in DEMO[:3]:
    win._set_task_cover(vid, make_cover(vid))
win.btn_queue.click()
app.processEvents()
qw = win.queue_win
qw.resize(760, 660)
qw.show()
app.processEvents()
qw.grab().save(os.path.join(OUT, "screenshot-queue.png"))

win.grab().save(os.path.join(OUT, "_full.png"))
IMG = Image.open(os.path.join(OUT, "_full.png"))
w, h = IMG.size
IMG.crop((0, int(h * 0.55), w, h)).save(os.path.join(OUT, "screenshot-log.png"))

BW, BH = 1280, 320
ban = Image.new("RGB", (BW, BH), (12, 17, 28))
bd = ImageDraw.Draw(ban)
for y in range(BH):
    k = y / BH
    bd.line([(0, y), (BW, y)], fill=(int(14 + 26 * k), int(22 + 36 * k), int(40 + 55 * k)))
glow = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
for cx, cy, r, col in ((1010, 90, 120, (60, 120, 255)), (1140, 240, 70, (120, 80, 255)), (60, 270, 90, (40, 200, 170))):
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (46,))
ban = Image.alpha_composite(ban.convert("RGBA"), glow).convert("RGB")
bd = ImageDraw.Draw(ban)
bd.text((70, 92), "B站音游搬运助手", font=ImageFont.truetype(FONT, 64), fill=(255, 255, 255))
bd.text((72, 178), "YouTube 下载 · 标题/简介翻译 · 一键上传 B 站 · 任务队列", font=ImageFont.truetype(FONT, 26), fill=(150, 170, 205))
bd.text((72, 222), "PySide6 6.12  ·  Python 3.12  ·  Windows 10/11  ·  v1.0", font=ImageFont.truetype(FONT, 20), fill=(110, 130, 165))
ban.save(os.path.join(OUT, "banner.png"))

frames = []
captions = ["① 按频道拉取：标注发布时间，自动跳过已搬运",
            "② 任务队列：开始/暂停/停止，卡片实时进度",
            "③ 日志：分级着色，每一步都看得见"]
for name, cap in zip(("screenshot-channel.png", "screenshot-queue.png", "screenshot-log.png"), captions):
    im = Image.open(os.path.join(OUT, name)).convert("RGB")
    im = im.resize((960, int(im.height * 960 / im.width)))
    bar = 46
    canvas = Image.new("RGB", (960, im.height + bar), (16, 22, 34))
    canvas.paste(im, (0, bar))
    d = ImageDraw.Draw(canvas)
    d.text((18, 12), cap, font=ImageFont.truetype(FONT, 22), fill=(210, 220, 240))
    frames.append(canvas)
frames[0].save(os.path.join(OUT, "demo.gif"), save_all=True, append_images=frames[1:],
               duration=[1500, 1500, 2000], loop=0, optimize=True)

os.remove(os.path.join(OUT, "_full.png"))
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(os.path.join(OUT, f)))
