# -*- coding: utf-8 -*-
"""渲染多页截图 + 功能卡片 + 两个动图（演示数据，无真实账号）。"""
import io
import os
import sys
import tempfile

SRC = r"D:\搬运工回家版\bili-mover-repo\src"
OUT = r"D:\搬运工回家版\bili-mover-repo\docs"
FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"
sys.path.insert(0, SRC)
os.environ["QT_QPA_PLATFORM"] = "windows"

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])

import app as m  # noqa: E402
from mover import bili, config as cfgmod, records  # noqa: E402
from widgets import set_cell  # noqa: E402

tmp = tempfile.mkdtemp(prefix="bm_demo2_")
cfgmod.ROOT = tmp
cfgmod.DATA_DIR = os.path.join(tmp, "data")
cfgmod.CONFIG_PATH = os.path.join(tmp, "config.json")
cfgmod.LOGIN_PATH = os.path.join(cfgmod.DATA_DIR, "login.json")
cfgmod.RECORDS_PATH = os.path.join(cfgmod.DATA_DIR, "records.json")
cfgmod.DOWNLOAD_DIR = os.path.join(cfgmod.DATA_DIR, "videos")


def cover(seed):
    w, h = 320, 180
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(20 + 26 * k), int(28 + 36 * k), int(48 + 56 * k)))
    d.text((w // 2, h // 2), seed[:2], font=ImageFont.truetype(FONT_B, 64),
           fill=(255, 255, 255), anchor="mm")
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


bili.check_login = lambda cred: (True, "演示")
bili.load_credential = lambda: object()
records.load = lambda: {}
records.get = lambda vid: {}
m.fetch_image = lambda url, proxy="": cover(str(url)[-12:])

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
    win._add_chv_row(vid, {"yt_id": vid, "title_orig": title,
                           "url": f"https://youtu.be/{vid}", "handled": handled})
for vid, *_ in DEMO:
    win._set_chv_thumb(vid, cover(vid))

for i, (vid, title, _d, _h) in enumerate(DEMO[:4]):
    r = win.chk_tree.rowCount()
    win.chk_tree.insertRow(r)
    set_cell(win.chk_tree, r, 0, "", check=True, checked=(i < 3), data=f"i{i+1}")
    set_cell(win.chk_tree, r, 1, "✓ 待搬运")
    set_cell(win.chk_tree, r, 2, "示例频道")
    set_cell(win.chk_tree, r, 3, "「演示」中文标题 " + str(i + 1))
    set_cell(win.chk_tree, r, 4, title)
    set_cell(win.chk_tree, r, 5, f"https://youtu.be/{vid}")

win.log("已连接 B 站（演示）", "ok")
win.log("拉取频道视频（全部）…", "step")
win.log("共 6 条，已搬运 2 条，待搬运 4 条", "ok")
win.log("B 站限制上传时自动暂停 300 秒后重试本条", "warn")
win.log("上传成功：BV1xx411c7mD", "ok")
win.move(-3000, 0)
win.show()
app.processEvents()
os.makedirs(OUT, exist_ok=True)


def shot(name, tab=None):
    if tab is not None:
        win.tabs.setCurrentIndex(tab)
        app.processEvents()
    win.grab().save(os.path.join(OUT, name))


shot("screenshot-single.png", 0)
shot("screenshot-check.png", 2)
shot("screenshot-channel.png", 3)
shot("screenshot-channels.png", 4)
shot("screenshot-settings.png", 5)

# 队列
win.tabs.setCurrentIndex(3)
for vid, title, *_ in DEMO[:3]:
    win.add_to_queue({"yt_id": vid, "title_orig": title, "url": f"https://youtu.be/{vid}",
                      "name": "示例作者", "title_cn": title, "channel": "示例频道"})
for vid, *_ in DEMO[:3]:
    win._set_task_cover(vid, cover(vid))
win.btn_queue.click()
app.processEvents()
qw = win.queue_win
qw.resize(760, 640)
qw.show()
app.processEvents()
qw.grab().save(os.path.join(OUT, "screenshot-queue.png"))

# 日志特写
shot("_full.png", 3)
full = Image.open(os.path.join(OUT, "_full.png"))
w, h = full.size
full.crop((0, int(h * 0.56), w, h)).save(os.path.join(OUT, "screenshot-log.png"))

# 功能卡片（彩色文字用图片实现）
CARDS = [
    ("按频道搬运", "全量拉取 · 发布时间 · 默认合集", (58, 120, 255)),
    ("任务队列", "开始 / 暂停 / 停止 / 实时进度", (46, 190, 140)),
    ("限流保护", "自动暂停重试 · 断点续传", (245, 160, 60)),
    ("检查更新", "只看最近 7 天 · 自动去重", (170, 100, 240)),
]
CW, CH, GAP = 300, 150, 24
cards = Image.new("RGB", (CW * 4 + GAP * 3 + 40, CH + 40), (10, 14, 22))
cd = ImageDraw.Draw(cards)
for i, (title, sub, col) in enumerate(CARDS):
    x = 20 + i * (CW + GAP)
    y = 20
    box = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, CW - 1, CH - 1], radius=18, fill=(22, 28, 40, 255),
                         outline=col + (140,), width=2)
    bd.rounded_rectangle([0, 0, 6, CH - 1], radius=3, fill=col + (255,))
    bd.text((26, 24), title, font=ImageFont.truetype(FONT_B, 26), fill=col)
    bd.text((26, 70), sub, font=ImageFont.truetype(FONT, 16), fill=(150, 162, 185))
    cards.paste(box, (x, y), box)
cards.save(os.path.join(OUT, "features.png"))

# 动图 1：三步流程
frames = []
for name, cap in zip(("screenshot-channel.png", "screenshot-queue.png", "screenshot-log.png"),
                     ["① 按频道拉取：标注发布时间，自动跳过已搬运",
                      "② 任务队列：卡片式进度，随时暂停/继续",
                      "③ 分级日志：每一步动作都看得见"]):
    im = Image.open(os.path.join(OUT, name)).convert("RGB")
    im = im.resize((960, int(im.height * 960 / im.width)))
    canvas = Image.new("RGB", (960, im.height + 46), (16, 22, 34))
    canvas.paste(im, (0, 46))
    ImageDraw.Draw(canvas).text((18, 12), cap, font=ImageFont.truetype(FONT, 22), fill=(210, 220, 240))
    frames.append(canvas)
frames[0].save(os.path.join(OUT, "demo.gif"), save_all=True, append_images=frames[1:],
               duration=[1500, 1500, 2000], loop=0, optimize=True)

# 动图 2：页面巡览
tour = []
for name, cap in zip(("screenshot-single.png", "screenshot-check.png", "screenshot-channels.png", "screenshot-settings.png"),
                     ["单个搬运", "检查更新（最近 7 天）", "作者频道", "设置"]):
    im = Image.open(os.path.join(OUT, name)).convert("RGB")
    im = im.resize((900, int(im.height * 900 / im.width)))
    canvas = Image.new("RGB", (900, im.height + 40), (16, 22, 34))
    canvas.paste(im, (0, 40))
    ImageDraw.Draw(canvas).text((18, 10), cap, font=ImageFont.truetype(FONT, 20), fill=(200, 214, 236))
    tour.append(canvas)
tour[0].save(os.path.join(OUT, "tour.gif"), save_all=True, append_images=tour[1:],
             duration=1200, loop=0, optimize=True)

os.remove(os.path.join(OUT, "_full.png"))
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(os.path.join(OUT, f)))
