# -*- coding: utf-8 -*-
"""B站音游搬运助手 - 图形界面（PySide6 现代版 v2）。

相比旧版的改动（只改 UI 与任务调度，核心 mover 逻辑不动）：
1. 按频道搬运：筛选后「全选」只作用于可见且可勾选的行，已搬运行不再被顺带选中。
2. 任务队列：开始/暂停/恢复/停止状态机重做，队列卡片带实时进度与状态；暂停在处理完当前条后生效，
   等待间隔可被停止打断，worker 用 try/finally 保证不会卡死。
3. 日志面板可拖大、按级别着色、带时间戳，并同步写 data/logs 下的日志文件。
4. 上传被 B 站限流/拦截时：自动暂停队列，默认等待 300 秒后自动重试同一条（等待可提前结束）。
5. 频道页「搬运选中项」也加入上传间隔与限流等待；上传成功后回写「已搬运」状态。
"""
import faulthandler
import html
import json
import os
import sys
import threading
import time
import traceback
from urllib.parse import quote

from PySide6.QtCore import QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mover import bili, config as cfgmod, pipeline, records, youtube
from style import QSS
import widgets
from widgets import (
    TaskCard,
    checked_rows,
    collection_text,
    fetch_image,
    make_collection_combo,
    make_table,
    pixmap_from_bytes,
    row_iid,
    set_cell,
    toggle_all_visible,
)

TIDS = (
    ("生活 / 搞笑", 138), ("生活 / 亲子", 254), ("生活 / 出行", 250), ("生活 / 三农", 251),
    ("生活 / 家居房产", 239), ("生活 / 手工", 161), ("生活 / 绘画", 162), ("生活 / 日常", 21),
    ("游戏 / 单机游戏", 17), ("游戏 / 网络游戏", 65), ("游戏 / 手机游戏", 172),
    ("游戏 / 电子竞技", 171), ("游戏 / 桌游棋牌", 173), ("游戏 / 音游", 136),
    ("游戏 / GMV", 121), ("游戏 / Mugen", 19), ("娱乐 / 综艺", 71), ("娱乐 / 娱乐杂谈", 241),
    ("娱乐 / 粉丝创作", 242), ("娱乐 / 明星综合", 137), ("知识 / 科学科普", 201),
    ("知识 / 社科·法律·心理", 124), ("知识 / 人文历史", 228), ("知识 / 财经商业", 207),
    ("知识 / 校园学习", 208), ("知识 / 职业职场", 209), ("知识 / 设计·创意", 229),
    ("知识 / 野生技能协会", 122), ("影视 / 影视杂谈", 182), ("影视 / 影视剪辑", 183),
    ("影视 / 小剧场", 85), ("影视 / 短片", 256), ("影视 / 预告·资讯", 184),
    ("音乐 / 翻唱", 31), ("音乐 / 演奏", 59), ("音乐 / 音乐综合", 130), ("音乐 / 音乐现场", 29),
    ("音乐 / MV", 193), ("音乐 / 音乐教学", 244), ("音乐 / 原创音乐", 28),
    ("音乐 / VOCALOID·UTAU", 30), ("音乐 / 乐评盘点", 243), ("动画 / MAD·AMV", 24),
    ("动画 / MMD·3D", 25), ("动画 / 短片·手书", 47), ("动画 / 配音", 257),
    ("动画 / 手办·模玩", 210), ("动画 / 特摄", 86), ("动画 / 动漫杂谈", 253), ("动画 / 综合", 27),
    ("时尚 / 美妆护肤", 157), ("时尚 / 仿妆cos", 252), ("时尚 / 穿搭", 158),
    ("时尚 / 时尚潮流", 159), ("美食 / 美食制作", 76), ("美食 / 美食侦探", 212),
    ("美食 / 美食测评", 213), ("美食 / 田园美食", 214), ("美食 / 美食记录", 215),
    ("汽车 / 赛车", 245), ("汽车 / 改装玩车", 246), ("汽车 / 新能源车", 247), ("汽车 / 房车", 248),
    ("汽车 / 摩托车", 240), ("汽车 / 购车攻略", 227), ("汽车 / 汽车生活", 176),
    ("运动 / 篮球", 235), ("运动 / 足球", 249), ("运动 / 健身", 164), ("运动 / 竞技体育", 236),
    ("运动 / 运动文化", 237), ("运动 / 运动综合", 238), ("科技 / 数码", 95),
    ("科技 / 软件应用", 230), ("科技 / 计算机技术", 231), ("科技 / 科工机械", 232),
    ("科技 / 极客DIY", 233), ("动物圈 / 喵星人", 218), ("动物圈 / 汪星人", 219),
    ("动物圈 / 小宠异宠", 222), ("动物圈 / 野生动物", 221), ("动物圈 / 动物二创", 220),
    ("动物圈 / 动物综合", 75), ("舞蹈 / 宅舞", 20), ("舞蹈 / 舞蹈综合", 154),
    ("舞蹈 / 手势·网红舞", 255), ("舞蹈 / 街舞", 198), ("舞蹈 / 明星舞蹈", 199),
    ("舞蹈 / 国风舞蹈", 200), ("舞蹈 / 舞蹈教程", 156), ("国创 / 国产动画", 153),
    ("国创 / 国产原创相关", 168), ("国创 / 布袋戏", 169), ("国创 / 资讯", 170),
    ("国创 / 动态漫·广播剧", 195), ("鬼畜 / 鬼畜调教", 22), ("鬼畜 / 音MAD", 26),
    ("鬼畜 / 人力VOCALOID", 126), ("鬼畜 / 鬼畜剧场", 216), ("鬼畜 / 教程演示", 127),
    ("纪录片 / 人文·历史", 37), ("纪录片 / 科学·探索·自然", 178), ("纪录片 / 军事", 179),
    ("纪录片 / 社会·美食·旅行", 180), ("番剧 / 资讯", 51), ("番剧 / 官方延伸", 152),
    ("番剧 / 完结动画", 32), ("番剧 / 连载动画", 33), ("电视剧 / 国产剧", 185),
    ("电影 / 国产电影", 147),
)

QUALITY_CHOICES = [("hd（1080p mp4，推荐）", "hd"), ("best（最高画质，可能较大）", "best")]
DESC_CHOICES = [("译文 + 原文", "both"), ("仅原文", "original"), ("仅译文", "translate")]
COPYRIGHT_CHOICES = [("转载（标注原链接）", "reprint"), ("自制（原创）", "original")]
ENGINE_CHOICES = [("自动（有 key 用 LLM）", "auto"), ("免费 Google", "google"),
                  ("免费 MyMemory", "mymemory"), ("大模型 LLM", "llm")]
BROWSER_CHOICES = [("不使用", ""), ("Edge", "edge"), ("Chrome", "chrome"),
                   ("Firefox", "firefox"), ("Brave", "brave")]

# B 站限流 / 拦截的识别词与错误码（命中即视为"被限制"，暂停后重试）
RATE_LIMIT_WORDS = ("过快", "频繁", "限流", "风控", "操作太", "频率限制", "稍后重试",
                    "超过上限", "超过限制", "上传过快", "rate limit", "too many")
RATE_LIMIT_CODES = ("-799", "-104", " 406", "code 406", " 412", "code 412", "20001")

LOG_COLORS = {
    "info": "#3a4048",
    "ok": "#1d7f3d",
    "warn": "#a86b12",
    "err": "#b8382f",
    "step": "#2f6fd0",
    "muted": "#8a919f",
}


def _asset_path(name):
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)


_CRASH_FH = None


def _install_crash_logging():
    global _CRASH_FH
    try:
        os.makedirs(cfgmod.DATA_DIR, exist_ok=True)
        _CRASH_FH = open(os.path.join(cfgmod.DATA_DIR, "crash.log"), "a",
                         encoding="utf-8", buffering=1)
        _CRASH_FH.write(chr(10) + "===== start " + time.strftime("%Y-%m-%d %H:%M:%S") + " =====" + chr(10))
        faulthandler.enable(file=_CRASH_FH)
    except Exception:  # noqa: BLE001
        pass

    def _hook(t, v, tb):
        try:
            with open(os.path.join(cfgmod.DATA_DIR, "crash.log"), "a", encoding="utf-8") as f:
                f.write("=== unhandled exception ===" + chr(10))
                traceback.print_exception(t, v, tb, file=f)
        except Exception:  # noqa: BLE001
            pass
        sys.__excepthook__(t, v, tb)

    sys.excepthook = _hook
    try:
        threading.excepthook = lambda a: _hook(a.exc_type, a.exc_value, a.exc_traceback)
    except Exception:  # noqa: BLE001
        pass

def _slot_guard():
    import functools
    import types
    for name, attr in list(MainWindow.__dict__.items()):
        if name.startswith('__') or name == 'log' or name.endswith('_sig'):
            continue
        if not isinstance(attr, types.FunctionType):
            continue

        def make(fn, nm):
            @functools.wraps(fn)
            def wrapper(self, *a, **k):
                try:
                    return fn(self, *a, **k)
                except Exception:  # noqa: BLE001
                    try:
                        with open(os.path.join(cfgmod.DATA_DIR, 'crash.log'), 'a', encoding='utf-8') as f:
                            f.write('=== slot exception: ' + nm + ' ===' + chr(10))
                            traceback.print_exc(file=f)
                    except Exception:
                        pass
                    try:
                        self.log('界面回调出错（已拦截，程序继续）: ' + nm, 'err')
                    except Exception:
                        pass
            return wrapper

        setattr(MainWindow, name, make(attr, name))

def main_entry():
    _install_crash_logging()
    _slot_guard()
    import atexit
    def _bye():
        try:
            with open(os.path.join(cfgmod.DATA_DIR, 'crash.log'), 'a', encoding='utf-8') as f:
                f.write('=== exit ' + time.strftime('%Y-%m-%d %H:%M:%S') + ' ===' + chr(10))
        except Exception:
            pass
    atexit.register(_bye)
    try:
        with open(os.path.join(cfgmod.DATA_DIR, 'crash.log'), 'a', encoding='utf-8') as f:
            f.write('=== start ' + time.strftime('%Y-%m-%d %H:%M:%S') + ' pid=' + str(os.getpid()) + ' ===' + chr(10))
    except Exception:
        pass
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    icon = QIcon(_asset_path("icon.ico"))
    if not icon.isNull():
        app.setWindowIcon(icon)
    app.setStyleSheet(QSS)
    app.setFont(QFont("Microsoft YaHei UI", 9))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


class MainWindow(QMainWindow):
    # ---- 线程 → UI 信号 ----
    log_sig = Signal(str, str)
    error_sig = Signal(str)
    busy_sig = Signal(bool)
    login_state_sig = Signal(bool, str)
    qr_sig = Signal(bytes)
    qr_state_sig = Signal(str)
    qr_done_sig = Signal()
    single_ready_sig = Signal(dict)
    cover_sig = Signal(str, bytes)
    item_ready_sig = Signal(str, dict)
    chv_ready_sig = Signal(str, dict)
    collections_sig = Signal(list)
    chv_thumb_sig = Signal(str, bytes)
    chv_date_sig = Signal(str, str)
    chv_filter_refresh_sig = Signal()
    task_add_sig = Signal(dict)
    task_cover_sig = Signal(str, bytes)
    task_done_sig = Signal(str)
    task_state_sig = Signal(str, str, str, float)
    progress_sig = Signal(str, str, float, str)
    status_sig = Signal(str, str)
    queue_status_sig = Signal(str)
    queue_done_sig = Signal(str)
    preview_ready_sig = Signal(dict)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("B站音游搬运助手")
        self.resize(1260, 860)
        self.setMinimumSize(1080, 720)

        self.cfg = cfgmod.load_config()
        self.cred = bili.load_credential()

        self.busy = False
        self.single_item = None
        self.items = {}          # iid -> item       批量搬运
        self.task_items = {}     # iid -> item       任务队列
        self.task_cards = {}     # iid -> TaskCard
        self.chk_items = {}      # iid -> item       检查更新
        self.chv_items = {}      # iid -> item       按频道搬运
        self.collections = []
        self.chv_dates = self._load_chv_dates()
        self.downloaded = None
        self._iid_seq = 0
        self.chv_gen = 0
        self.chk_gen = 0
        self.qr_win = None
        self.queue_win = None

        # 队列状态机
        self.queue_pause_event = threading.Event()
        self.queue_pause_event.set()
        self.queue_stop = False
        self.queue_running = False
        self._in_rate_wait = False
        self._rate_resume = threading.Event()
        self._schedule_fired = False
        self.queue_total = 0
        self.queue_done = 0
        self._current_iid = ""

        self.queue_timer = QTimer(self)
        self.queue_timer.timeout.connect(self._check_queue_schedule)
        self.queue_timer.start(1000)

        self._build_ui()
        self._connect_signals()
        self._refresh_login_state()
        self._populate_collection_combo(self.single_collection)
        self._populate_collection_combo(self.chv_collection)
        self._schedule_auto_check()
        self.log("就绪。先确认右上角登录状态，然后粘贴 YouTube 链接或从「按频道搬运」开始。", "muted")

    # ================= 视觉 =================

    def _apply_icon(self):
        pix = QPixmap(64, 64)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#fb7299"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, 64, 64, 14, 14)
        p.setPen(QColor("#ffffff"))
        f = QFont("Microsoft YaHei UI", 26)
        f.setBold(True)
        p.setFont(f)
        p.drawText(pix.rect(), Qt.AlignCenter, "B")
        p.end()
        self.setWindowIcon(QIcon(pix))

    def _card(self, margins=(16, 14, 16, 14), spacing=10, name="card"):
        frame = QFrame()
        frame.setObjectName(name)
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(*margins)
        lay.setSpacing(spacing)
        return frame, lay

    def _hline(self):
        line = QFrame()
        line.setObjectName("hLine")
        line.setFixedHeight(1)
        return line

    # ================= UI 构建 =================

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 8)
        root.setSpacing(10)

        root.addWidget(self._build_top())

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(self._tab_single(), "单个搬运")
        self.tabs.addTab(self._tab_batch(), "批量搬运")
        self.tabs.addTab(self._tab_check(), "检查更新")
        self.tabs.addTab(self._tab_channel_move(), "按频道搬运")
        self.tabs.addTab(self._tab_channels(), "作者频道")
        self.tabs.addTab(self._tab_settings(), "设置")
        split = QSplitter(Qt.Vertical)
        split.setChildrenCollapsible(False)
        split.addWidget(self.tabs)
        split.addWidget(self._build_log())
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 0)
        split.setSizes([600, 210])
        root.addWidget(split, 1)

        bar = QStatusBar()
        self.setStatusBar(bar)
        self.status_left = QLabel("就绪")
        self.status_left.setObjectName("muted")
        bar.addWidget(self.status_left, 1)
        self.busy_dot = QLabel("空闲")
        self.busy_dot.setObjectName("statusPill")
        self.busy_dot.setProperty("tone", "idle")
        bar.addPermanentWidget(self.busy_dot)

    def _pill(self, text, tone="idle"):
        lb = QLabel(text)
        lb.setObjectName("statusPill")
        lb.setProperty("tone", tone)
        return lb

    def _build_top(self):
        card, lay = self._card(margins=(16, 12, 16, 12), spacing=0)
        row = QHBoxLayout()
        row.setSpacing(12)

        logo = QLabel("B")
        logo.setObjectName("logo")
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignCenter)
        row.addWidget(logo)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t = QLabel("B站音游搬运助手")
        t.setObjectName("title")
        title_col.addWidget(t)
        sub = QLabel("YouTube → Bilibili · 本地运行 · 只把视频发到 B 站")
        sub.setObjectName("subtitle")
        title_col.addWidget(sub)
        row.addLayout(title_col)
        row.addStretch(1)

        self.login_label = self._pill("登录状态：检测中…", "idle")
        row.addWidget(self.login_label)
        self.btn_login = QPushButton("扫码登录 B 站")
        self.btn_login.setObjectName("primary")
        row.addWidget(self.btn_login)
        self.btn_queue = QPushButton("任务队列")
        row.addWidget(self.btn_queue)
        self.btn_check = QPushButton("检查频道更新")
        row.addWidget(self.btn_check)

        lay.addLayout(row)
        return card

    def _build_log(self):
        card, lay = self._card(margins=(14, 10, 14, 10), spacing=6)
        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel("运行日志")
        title.setObjectName("sectionTitle")
        head.addWidget(title)
        hint = QLabel("下载 / 翻译 / 上传每一步都会写在这里，可拖动上方分隔条放大")
        hint.setObjectName("hint")
        head.addWidget(hint)
        head.addStretch(1)
        self.btn_log_copy = QPushButton("复制")
        self.btn_log_copy.setObjectName("ghost")
        head.addWidget(self.btn_log_copy)
        self.btn_log_open = QPushButton("日志目录")
        self.btn_log_open.setObjectName("ghost")
        head.addWidget(self.btn_log_open)
        self.btn_log_clear = QPushButton("清空")
        self.btn_log_clear.setObjectName("ghost")
        head.addWidget(self.btn_log_clear)
        lay.addLayout(head)

        self.log_view = QTextEdit()
        self.log_view.setObjectName("logView")
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(140)
        self.log_view.document().setMaximumBlockCount(5000)
        lay.addWidget(self.log_view, 1)

        self.btn_log_clear.clicked.connect(self.log_view.clear)
        self.btn_log_copy.clicked.connect(self._copy_log)
        self.btn_log_open.clicked.connect(self._open_log_dir)
        return card

    # ---------------- 单个搬运 ----------------

    def _tab_single(self):
        card, lay = self._card()
        row = QHBoxLayout()
        row.setSpacing(8)
        lb = QLabel("YouTube 链接")
        lb.setObjectName("sectionTitle")
        row.addWidget(lb)
        self.single_url = QLineEdit()
        self.single_url.setPlaceholderText("https://www.youtube.com/watch?v=…")
        row.addWidget(self.single_url, 1)
        self.btn_paste = QPushButton("粘贴")
        row.addWidget(self.btn_paste)
        self.btn_prepare_single = QPushButton("抓取并翻译")
        self.btn_prepare_single.setObjectName("primary")
        row.addWidget(self.btn_prepare_single)
        lay.addLayout(row)

        mid = QHBoxLayout()
        mid.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(8)
        self.cover_label = QLabel("（封面预览）")
        self.cover_label.setObjectName("taskCover")
        self.cover_label.setFixedSize(260, 146)
        self.cover_label.setAlignment(Qt.AlignCenter)
        left.addWidget(self.cover_label)
        self.info_orig = QLabel("")
        self.info_orig.setWordWrap(True)
        self.info_orig.setObjectName("hint")
        self.info_orig.setFixedWidth(260)
        left.addWidget(self.info_orig)
        left.addStretch(1)
        mid.addLayout(left, 0)

        right = QVBoxLayout()
        right.setSpacing(6)
        form = QHBoxLayout()
        form.setSpacing(8)
        form.addWidget(self._form_label("作者显示名"))
        self.single_name = QLineEdit()
        self.single_name.setPlaceholderText("B 站标题前缀，如 作者名")
        form.addWidget(self.single_name, 1)
        right.addLayout(form)

        form2 = QHBoxLayout()
        form2.setSpacing(8)
        form2.addWidget(self._form_label("中文标题"))
        self.single_title = QLineEdit()
        form2.addWidget(self.single_title, 1)
        right.addLayout(form2)

        form3 = QHBoxLayout()
        form3.setSpacing(8)
        form3.addWidget(self._form_label("标签"))
        self.single_tags = QLineEdit()
        self.single_tags.setPlaceholderText("逗号分隔，如：音游, DJMAX")
        form3.addWidget(self.single_tags, 1)
        right.addLayout(form3)

        right.addWidget(self._form_label("简介（可编辑）"))
        self.single_desc = QTextEdit()
        self.single_desc.setMinimumHeight(150)
        right.addWidget(self.single_desc, 1)
        mid.addLayout(right, 1)
        lay.addLayout(mid, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        bottom.addWidget(QLabel("合集"))
        self.single_collection = QComboBox()
        self.single_collection.setMinimumWidth(200)
        bottom.addWidget(self.single_collection)
        self.btn_col_refresh = QPushButton("刷新合集")
        bottom.addWidget(self.btn_col_refresh)
        self.btn_col_add = QPushButton("添加合集")
        bottom.addWidget(self.btn_col_add)
        self.single_col_create = QCheckBox("不存在时自动创建")
        bottom.addWidget(self.single_col_create)
        bottom.addStretch(1)
        self.btn_download = QPushButton("下载（暂不发布）")
        bottom.addWidget(self.btn_download)
        self.btn_preview = QPushButton("播放预览")
        self.btn_preview.setEnabled(False)
        bottom.addWidget(self.btn_preview)
        self.btn_upload_single = QPushButton("上传到 B 站")
        self.btn_upload_single.setObjectName("primary")
        bottom.addWidget(self.btn_upload_single)
        lay.addLayout(bottom)
        return card

    def _form_label(self, text):
        lb = QLabel(text)
        lb.setObjectName("muted")
        lb.setFixedWidth(78)
        return lb

    # ---------------- 批量搬运 ----------------

    def _tab_batch(self):
        card, lay = self._card()
        row = QHBoxLayout()
        row.setSpacing(8)
        lb = QLabel("每行一个链接")
        lb.setObjectName("sectionTitle")
        row.addWidget(lb)
        self.btn_paste_urls = QPushButton("粘贴")
        row.addWidget(self.btn_paste_urls)
        self.btn_prepare_batch = QPushButton("抓取全部")
        self.btn_prepare_batch.setObjectName("primary")
        row.addWidget(self.btn_prepare_batch)
        self.btn_batch_all = QPushButton("全选")
        row.addWidget(self.btn_batch_all)
        self.btn_batch_none = QPushButton("全不选")
        row.addWidget(self.btn_batch_none)
        row.addStretch(1)
        lay.addLayout(row)

        self.batch_urls = QTextEdit()
        self.batch_urls.setPlaceholderText("# 注释行会被忽略，每行一个 YouTube 链接")
        self.batch_urls.setFixedHeight(88)
        lay.addWidget(self.batch_urls)

        self.batch_tree = make_table(
            ["选", "状态", "作者", "中文标题", "原标题", "链接"],
            [44, 120, 130, 260, 260, 220])
        self.batch_tree.setMinimumHeight(220)
        lay.addWidget(self.batch_tree, 1)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.btn_batch_up = QPushButton("搬运选中项 →")
        self.btn_batch_up.setObjectName("primary")
        bottom.addWidget(self.btn_batch_up)
        lay.addLayout(bottom)
        return card

    # ---------------- 检查更新 ----------------

    def _tab_check(self):
        card, lay = self._card()
        row = QHBoxLayout()
        row.setSpacing(8)
        lb = QLabel("检查作者频道的新视频")
        lb.setObjectName("sectionTitle")
        row.addWidget(lb)
        hint = QLabel("只检查最近 7 天的新视频；已搬运过的（本地记录或 B 站投稿里有的）自动排除")
        hint.setObjectName("hint")
        row.addWidget(hint)
        row.addStretch(1)
        self.btn_check_now = QPushButton("立即检查")
        self.btn_check_now.setObjectName("primary")
        row.addWidget(self.btn_check_now)
        self.btn_check_all = QPushButton("全选")
        row.addWidget(self.btn_check_all)
        self.btn_check_none = QPushButton("全不选")
        row.addWidget(self.btn_check_none)
        lay.addLayout(row)

        self.chk_tree = make_table(
            ["选", "状态", "作者", "中文标题", "原标题", "链接"],
            [44, 120, 130, 260, 260, 220])
        self.chk_tree.setMinimumHeight(220)
        lay.addWidget(self.chk_tree, 1)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.btn_chk_add = QPushButton("加入任务队列")
        bottom.addWidget(self.btn_chk_add)
        self.btn_chk_up = QPushButton("直接搬运选中项 →")
        self.btn_chk_up.setObjectName("primary")
        bottom.addWidget(self.btn_chk_up)
        lay.addLayout(bottom)
        return card

    # ---------------- 按频道搬运 ----------------

    def _tab_channel_move(self):
        card, lay = self._card()

        chips_row = QHBoxLayout()
        chips_row.setSpacing(8)
        chips_row.addWidget(QLabel("我的频道"))
        self.chv_chips = QHBoxLayout()
        self.chv_chips.setSpacing(6)
        chips_row.addLayout(self.chv_chips)
        chips_row.addStretch(1)
        self.btn_chv_refresh = QPushButton("刷新频道")
        chips_row.addWidget(self.btn_chv_refresh)
        lay.addLayout(chips_row)

        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        lb = QLabel("频道链接")
        lb.setObjectName("muted")
        lb.setFixedWidth(60)
        url_row.addWidget(lb)
        self.chv_url = QLineEdit()
        self.chv_url.setPlaceholderText("https://www.youtube.com/@频道名  或 /channel/UC…  或频道主页")
        url_row.addWidget(self.chv_url, 1)
        self.btn_chv_list = QPushButton("获取视频列表")
        self.btn_chv_list.setObjectName("primary")
        url_row.addWidget(self.btn_chv_list)
        lay.addLayout(url_row)

        col_row = QHBoxLayout()
        col_row.setSpacing(8)
        clb = QLabel("加入合集")
        clb.setObjectName("muted")
        clb.setFixedWidth(60)
        col_row.addWidget(clb)
        self.chv_collection = QComboBox()
        self.chv_collection.setMinimumWidth(220)
        col_row.addWidget(self.chv_collection)
        self.btn_chv_col_refresh = QPushButton("刷新合集")
        col_row.addWidget(self.btn_chv_col_refresh)
        self.btn_chv_col_add = QPushButton("添加合集")
        col_row.addWidget(self.btn_chv_col_add)
        self.chv_col_create = QCheckBox("不存在时自动创建")
        col_row.addWidget(self.chv_col_create)
        col_row.addStretch(1)
        lay.addLayout(col_row)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        flb = QLabel("筛选")
        flb.setObjectName("muted")
        flb.setFixedWidth(60)
        filter_row.addWidget(flb)
        self.chv_filter = QComboBox()
        self.chv_filter.addItems(["全部", "未搬运", "已搬运"])
        self.chv_filter.setFixedWidth(120)
        filter_row.addWidget(self.chv_filter)
        hint = QLabel("拉取该频道全部视频；筛选只影响显示，「全选」只勾可见的待搬运项")
        hint.setObjectName("hint")
        filter_row.addWidget(hint)
        filter_row.addStretch(1)
        lay.addLayout(filter_row)

        self.chv_tree = make_table(
            ["选", "封面", "状态", "发布时间", "视频标题（原文）", "合集", "链接"],
            [44, 128, 92, 96, 300, 170, 170])
        self.chv_tree.setColumnWidth(0, 44)
        self.chv_tree.setMinimumHeight(260)
        lay.addWidget(self.chv_tree, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.btn_chv_all = QPushButton("全选")
        bottom.addWidget(self.btn_chv_all)
        self.btn_chv_none = QPushButton("全不选")
        bottom.addWidget(self.btn_chv_none)
        bottom.addStretch(1)
        self.btn_chv_add = QPushButton("加入任务列表")
        bottom.addWidget(self.btn_chv_add)
        self.btn_chv_up = QPushButton("搬运选中项 →")
        self.btn_chv_up.setObjectName("primary")
        bottom.addWidget(self.btn_chv_up)
        lay.addLayout(bottom)
        return card

    # ---------------- 作者频道 ----------------

    def _tab_channels(self):
        card, lay = self._card()
        row = QHBoxLayout()
        row.setSpacing(8)
        lb = QLabel("内置作者频道")
        lb.setObjectName("sectionTitle")
        row.addWidget(lb)
        hint = QLabel("「社区名」会作为 B 站标题前缀；检查更新时只用启用的频道")
        hint.setObjectName("hint")
        row.addWidget(hint)
        row.addStretch(1)
        self.btn_ch_add = QPushButton("添加")
        self.btn_ch_add.setObjectName("primary")
        row.addWidget(self.btn_ch_add)
        self.btn_ch_edit = QPushButton("编辑")
        row.addWidget(self.btn_ch_edit)
        self.btn_ch_del = QPushButton("删除")
        self.btn_ch_del.setObjectName("danger")
        row.addWidget(self.btn_ch_del)
        lay.addLayout(row)

        self.ch_tree = QTreeWidget()
        self.ch_tree.setColumnCount(3)
        self.ch_tree.setHeaderLabels(["社区名", "频道链接", "启用"])
        self.ch_tree.setRootIsDecorated(False)
        self.ch_tree.setAlternatingRowColors(True)
        self.ch_tree.setColumnWidth(0, 180)
        self.ch_tree.setColumnWidth(1, 560)
        lay.addWidget(self.ch_tree, 1)
        return card

    # ---------------- 设置 ----------------

    def _tab_settings(self):
        card, lay = self._card()
        head = QHBoxLayout()
        t = QLabel("设置")
        t.setObjectName("sectionTitle")
        head.addWidget(t)
        hint = QLabel("改完点「保存设置」；带 * 的项影响投稿，改动前先确认")
        hint.setObjectName("hint")
        head.addWidget(hint)
        head.addStretch(1)
        lay.addLayout(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        form = QVBoxLayout(body)
        form.setContentsMargins(4, 4, 12, 8)
        form.setSpacing(8)

        self.s_fields = {}
        self.s_bools = {}
        self._settings_count = 0

        def section(text):
            lb = QLabel(text)
            lb.setObjectName("sectionTitle")
            form.addWidget(lb)

        def add(key, label, kind="text", choices=None, placeholder=""):
            row = QHBoxLayout()
            row.setSpacing(10)
            lb = QLabel(label)
            lb.setObjectName("muted")
            lb.setMinimumWidth(230)
            row.addWidget(lb)
            if kind == "bool":
                w = QCheckBox()
                self.s_bools[key] = w
                row.addWidget(w)
                row.addStretch(1)
            elif kind == "combo":
                w = QComboBox()
                for txt, val in choices or []:
                    w.addItem(txt, val)
                self.s_fields[key] = w
                row.addWidget(w)
                row.addStretch(1)
            elif kind == "password":
                w = QLineEdit()
                w.setEchoMode(QLineEdit.Password)
                w.setPlaceholderText(placeholder)
                self.s_fields[key] = w
                row.addWidget(w, 1)
            else:
                w = QLineEdit()
                w.setPlaceholderText(placeholder)
                self.s_fields[key] = w
                row.addWidget(w, 1)
            form.addLayout(row)
            self._settings_count += 1
            return w

        section("基础")
        self.tid_parent = QComboBox()
        row = QHBoxLayout()
        row.setSpacing(10)
        lb = QLabel("一级分区")
        lb.setObjectName("muted")
        lb.setMinimumWidth(230)
        row.addWidget(lb)
        row.addWidget(self.tid_parent)
        row.addStretch(1)
        form.addLayout(row)
        row2 = QHBoxLayout()
        row2.setSpacing(10)
        lb2 = QLabel("二级分区")
        lb2.setObjectName("muted")
        lb2.setMinimumWidth(230)
        row2.addWidget(lb2)
        self.tid_combo = QComboBox()
        row2.addWidget(self.tid_combo)
        row2.addStretch(1)
        form.addLayout(row2)

        section("投稿")
        add("tags", "默认标签（逗号分隔）")
        add("quality", "画质", "combo", QUALITY_CHOICES)
        add("desc_mode", "简介模式", "combo", DESC_CHOICES)
        add("copyright", "版权", "combo", COPYRIGHT_CHOICES)
        add("no_reprint", "禁止转载", "bool")
        add("up_close_danmu", "关闭弹幕", "bool")
        add("up_close_reply", "关闭评论", "bool")
        add("only_self", "仅自己可见（空间隐藏）", "bool")
        add("no_disturbance", "不推送到动态", "bool")
        add("delay_hours", "定时发布（小时后，0=立即）")
        add("keep_files", "上传后保留本地视频文件", "bool")

        section("任务与风控")
        add("max_new_per_channel", "每次检查每频道最多处理条数")
        add("upload_interval", "上传间隔（秒/个，0=不间隔；建议 60-120）")
        add("rate_limit_pause_sec", "被限流后自动等待（秒，默认 300）")
        add("check_interval_hours", "自动检查间隔（小时，0=关闭）")

        section("网络与 YouTube")
        add("proxy", "代理", placeholder="http://127.0.0.1:7890")
        add("yt_cookies_file", "YouTube cookies.txt 路径（可选）")
        add("yt_cookies_from_browser", "YouTube 登录态来源（遇到 Sign in to confirm 时选浏览器）",
            "combo", BROWSER_CHOICES)

        section("翻译")
        add("translate.engine", "翻译引擎", "combo", ENGINE_CHOICES)
        add("translate.llm_api", "LLM API 地址（OpenAI 兼容）",
            placeholder="https://api.deepseek.com/v1")
        add("translate.llm_key", "LLM API Key", "password")
        add("translate.llm_model", "LLM 模型名", placeholder="deepseek-chat")
        add("translate.llm_reasoning_effort", "LLM 推理强度（空/low/medium/high）")

        scroll.setWidget(body)
        lay.addWidget(scroll, 1)

        foot = QHBoxLayout()
        foot.setSpacing(8)
        self.btn_save = QPushButton("保存设置")
        self.btn_save.setObjectName("primary")
        foot.addWidget(self.btn_save)
        self.btn_export_cookies = QPushButton("从 Edge 导出 cookies.txt")
        foot.addWidget(self.btn_export_cookies)
        self.btn_clear_videos = QPushButton("清空本地视频")
        self.btn_clear_videos.setObjectName("danger")
        foot.addWidget(self.btn_clear_videos)
        foot.addStretch(1)
        privacy = QLabel("隐私说明：登录态、配置、记录只存本机；仅视频内容上传 B 站，"
                         "标题/简介文本会发给所选翻译引擎。")
        privacy.setObjectName("hint")
        foot.addWidget(privacy)
        lay.addLayout(foot)
        return card

    def _fill_settings(self):
        cfg = self.cfg
        self.tid_parent.blockSignals(True)
        self.tid_parent.clear()
        parents = []
        for label, _tid in TIDS:
            p = label.split(" / ")[0]
            if p not in parents:
                parents.append(p)
        self.tid_parent.addItems(parents)
        self.tid_parent.blockSignals(False)
        self.tid_parent.currentTextChanged.connect(self._fill_tid_subs)
        cur_tid = int(cfg.get("tid", 136) or 136)
        for label, tid in TIDS:
            if tid == cur_tid:
                self.tid_parent.setCurrentText(label.split(" / ")[0])
                break
        self._fill_tid_subs(self.tid_parent.currentText())
        idx = self.tid_combo.findData(cur_tid)
        if idx >= 0:
            self.tid_combo.setCurrentIndex(idx)

        for key, w in self.s_fields.items():
            val = cfg
            for part in key.split("."):
                val = (val or {}).get(part) if isinstance(val, dict) else None
            if val is None:
                val = ""
            if isinstance(w, QComboBox):
                data_idx = w.findData(str(val))
                if data_idx < 0:
                    data_idx = w.findText(str(val))
                if data_idx < 0:
                    data_idx = 0
                w.setCurrentIndex(data_idx)
            else:
                if key == "tags" and isinstance(val, list):
                    w.setText(", ".join(str(x) for x in val))
                else:
                    w.setText(str(val))
        for key, w in self.s_bools.items():
            w.setChecked(bool(cfg.get(key, False)))

    def _fill_tid_subs(self, parent_name):
        self.tid_combo.clear()
        for label, tid in TIDS:
            if label.split(" / ")[0] == parent_name:
                self.tid_combo.addItem(label.split(" / ")[1], tid)
        cur = int(self.cfg.get("tid", 136) or 136)
        idx = self.tid_combo.findData(cur)
        if idx >= 0:
            self.tid_combo.setCurrentIndex(idx)

    # ================= 信号 =================

    def _connect_signals(self):
        self.log_sig.connect(self.log)
        self.error_sig.connect(self._on_error)
        self.busy_sig.connect(self._set_busy)
        self.login_state_sig.connect(self._on_login_state)
        self.qr_sig.connect(self.show_qr)
        self.qr_state_sig.connect(self.qr_status)
        self.qr_done_sig.connect(self._on_qr_done)
        self.single_ready_sig.connect(self._fill_single)
        self.cover_sig.connect(self.show_cover)
        self.item_ready_sig.connect(self.add_item_row)
        self.chv_ready_sig.connect(self._add_chv_row)
        self.collections_sig.connect(self._fill_collections)
        self.chv_thumb_sig.connect(self._set_chv_thumb)
        self.chv_date_sig.connect(self._set_chv_date)
        self.chv_filter_refresh_sig.connect(self._refresh_chv_filter)
        self.task_add_sig.connect(self._on_task_add)
        self.task_cover_sig.connect(self._set_task_cover)
        self.task_done_sig.connect(self._on_task_done)
        self.task_state_sig.connect(self._set_task_state)
        self.progress_sig.connect(self._set_progress)
        self.status_sig.connect(self._set_status)
        self.queue_status_sig.connect(self._set_queue_status)
        self.queue_done_sig.connect(self._on_queue_done)
        self.preview_ready_sig.connect(self._on_preview_ready)

        self.btn_login.clicked.connect(self.do_login)
        self.btn_queue.clicked.connect(self._show_queue_window)
        self.btn_check.clicked.connect(self.do_check_channels)

        self.btn_paste.clicked.connect(self.paste_url)
        self.btn_prepare_single.clicked.connect(self.do_prepare_single)
        self.btn_download.clicked.connect(self.do_download_only)
        self.btn_preview.clicked.connect(self.do_play_preview)
        self.btn_upload_single.clicked.connect(self.do_upload_only)
        self.btn_col_refresh.clicked.connect(self.refresh_collections)
        self.btn_col_add.clicked.connect(lambda: self.add_collection_name(self.single_collection))

        self.btn_paste_urls.clicked.connect(self.paste_urls)
        self.btn_prepare_batch.clicked.connect(self.do_prepare_batch)
        self.btn_batch_all.clicked.connect(lambda: toggle_all_visible(self.batch_tree, True))
        self.btn_batch_none.clicked.connect(lambda: toggle_all_visible(self.batch_tree, False))
        self.btn_batch_up.clicked.connect(self.do_batch_upload)

        self.btn_check_now.clicked.connect(self.do_check_channels)
        self.btn_check_all.clicked.connect(lambda: toggle_all_visible(self.chk_tree, True))
        self.btn_check_none.clicked.connect(lambda: toggle_all_visible(self.chk_tree, False))
        self.btn_chk_add.clicked.connect(self.add_chk_to_tasklist)
        self.btn_chk_up.clicked.connect(self.do_auto_upload)

        self.btn_chv_refresh.clicked.connect(self.refresh_channel_chips)
        self.btn_chv_list.clicked.connect(self.do_list_channel_videos)
        self.btn_chv_col_refresh.clicked.connect(self.refresh_collections)
        self.btn_chv_col_add.clicked.connect(lambda: self.add_collection_name(self.chv_collection))
        self.chv_filter.currentTextChanged.connect(self._apply_chv_filter)
        self.chv_collection.currentTextChanged.connect(self._on_chv_collection_changed)
        self.btn_chv_all.clicked.connect(lambda: toggle_all_visible(self.chv_tree, True))
        self.btn_chv_none.clicked.connect(lambda: toggle_all_visible(self.chv_tree, False))
        self.btn_chv_add.clicked.connect(self.add_chv_to_tasklist)
        self.btn_chv_up.clicked.connect(self.do_batch_upload_from_channel)

        self.btn_ch_add.clicked.connect(self.channel_add)
        self.btn_ch_edit.clicked.connect(self.channel_edit)
        self.btn_ch_del.clicked.connect(self.channel_del)

        self.btn_save.clicked.connect(self.save_settings)
        self.btn_export_cookies.clicked.connect(self.export_cookies)
        self.btn_clear_videos.clicked.connect(self.clear_local_videos)

        self.refresh_channel_tree()
        self.refresh_channel_chips()
        self._fill_settings()

    # ================= 日志 / 状态 =================

    def log(self, msg, level="info"):
        # 后台线程不能直接操作控件（会触发 Qt 原生崩溃），转成信号回 UI 线程
        app = QApplication.instance()
        if app is not None and QThread.currentThread() is not app.thread():
            self.log_sig.emit(str(msg), level)
            return
        ts = time.strftime("%H:%M:%S")
        color = LOG_COLORS.get(level, LOG_COLORS["info"])
        text = html.escape(str(msg))
        self.log_view.append(
            f'<span style="color:#a0a6b2">[{ts}]</span> '
            f'<span style="color:{color}">{text}</span>')
        try:
            os.makedirs(os.path.join(cfgmod.DATA_DIR, "logs"), exist_ok=True)
            path = os.path.join(cfgmod.DATA_DIR, "logs",
                                time.strftime("app-%Y%m%d.log"))
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"[{ts}][{level.upper()}] {msg}\n")
        except Exception:  # noqa: BLE001
            pass

    def _copy_log(self):
        QApplication.clipboard().setText(self.log_view.toPlainText())
        self.status_left.setText("日志已复制到剪贴板")

    def _open_log_dir(self):
        d = os.path.join(cfgmod.DATA_DIR, "logs")
        os.makedirs(d, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def _on_error(self, msg):
        self.log("错误: " + msg, "err")
        QMessageBox.critical(self, "出错了", msg)

    def _set_busy(self, busy):
        self.busy = busy
        self.busy_dot.setText("工作中…" if busy else "空闲")
        self.busy_dot.setProperty("tone", "busy" if busy else "idle")
        self.busy_dot.style().unpolish(self.busy_dot)
        self.busy_dot.style().polish(self.busy_dot)

    def _run_bg(self, fn, exclusive=True):
        if exclusive and self.busy:
            QMessageBox.information(self, "提示", "有任务正在执行，请稍候。")
            return
        self.busy_sig.emit(True)

        def wrap():
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                self.error_sig.emit(str(e))
            finally:
                self.busy_sig.emit(False)

        threading.Thread(target=wrap, daemon=True).start()

    def _set_status(self, iid, text):
        card = self.task_cards.get(iid)
        if card is not None:
            card.set_state("running", text)
            return
        for tree in (self.batch_tree, self.chk_tree, getattr(self, "chv_tree", None)):
            if tree is None:
                continue
            for r in range(tree.rowCount()):
                if row_iid(tree, r) == iid:
                    it = tree.item(r, 1)
                    if it is not None:
                        it.setText(text)

    def _set_progress(self, iid, phase, pct, speed):
        card = self.task_cards.get(iid)
        if card is not None:
            card.set_progress(phase, pct, speed)
            return
        txt = f"{phase} {pct:.0f}%"
        if speed:
            txt += f" {speed}"
        for tree in (self.batch_tree, self.chk_tree, getattr(self, "chv_tree", None)):
            if tree is None:
                continue
            for r in range(tree.rowCount()):
                if row_iid(tree, r) == iid:
                    it = tree.item(r, 1)
                    if it is not None:
                        it.setText(txt)

    def _set_task_state(self, iid, state, text, pct):
        card = self.task_cards.get(iid)
        if card is None:
            return
        card.set_state(state, text, pct)

    # ================= 登录 =================

    def _refresh_login_state(self):
        def worker():
            ok, name = bili.check_login(self.cred)
            self.login_state_sig.emit(ok, name)
        threading.Thread(target=worker, daemon=True).start()

    def _on_login_state(self, ok, name):
        if ok:
            self.login_label.setText(f"已登录 · {name}")
            self.login_label.setProperty("tone", "ok")
        else:
            self.login_label.setText(f"未登录 · {name}" if name else "未登录")
            self.login_label.setProperty("tone", "warn")
        self.login_label.style().unpolish(self.login_label)
        self.login_label.style().polish(self.login_label)

    def do_login(self):
        if self.qr_win is not None:
            self.qr_win.raise_()
            return

        def worker():
            try:
                cred = bili.login_with_qr(
                    qr_img_cb=lambda data: self.qr_sig.emit(data),
                    state_cb=lambda st: self.qr_state_sig.emit(str(st)))
                self.cred = cred
                self.login_state_sig.emit(True, "已登录")
                self.log("B 站登录成功", "ok")
            except Exception as e:  # noqa: BLE001
                self.error_sig.emit(f"登录失败：{e}")
            finally:
                self.qr_done_sig.emit()

        threading.Thread(target=worker, daemon=True).start()

    def show_qr(self, data):
        if self.qr_win is None:
            dlg = QDialog(self)
            dlg.setWindowTitle("扫码登录 B 站")
            v = QVBoxLayout(dlg)
            v.setContentsMargins(20, 18, 20, 16)
            v.setSpacing(10)
            tip = QLabel("用 B 站手机 App 扫码登录")
            tip.setObjectName("sectionTitle")
            v.addWidget(tip, 0, Qt.AlignHCenter)
            img = QLabel("加载中…")
            img.setFixedSize(240, 240)
            img.setAlignment(Qt.AlignCenter)
            img.setObjectName("taskCover")
            v.addWidget(img, 0, Qt.AlignHCenter)
            state = QLabel("等待扫码…")
            state.setObjectName("muted")
            v.addWidget(state, 0, Qt.AlignHCenter)
            self.qr_win = dlg
            self.qr_img = img
            self.qr_state = state
            dlg.finished.connect(self._on_qr_dlg_closed)
        pix = pixmap_from_bytes(data, 240, 240)
        if pix:
            self.qr_img.setPixmap(pix)
        self.qr_win.show()
        self.qr_win.raise_()

    def qr_status(self, state):
        if self.qr_win is not None:
            self.qr_state.setText(state)

    def _on_qr_done(self):
        if self.qr_win is not None:
            self.qr_win.accept()
            self.qr_win = None
        self._refresh_login_state()

    def _on_qr_dlg_closed(self, *_):
        self.qr_win = None

    # ================= 单个搬运 =================

    def paste_url(self):
        self.single_url.setText(QApplication.clipboard().text().strip())

    def do_prepare_single(self):
        url = self.single_url.text().strip()
        if not url:
            QMessageBox.warning(self, "提示", "先粘贴 YouTube 链接")
            return

        def worker():
            self.log(f"抓取视频信息: {url}", "step")
            item = pipeline.prepare(url, self.cfg,
                                    log=lambda m: self.log_sig.emit(m, "info"))
            self.single_ready_sig.emit(item)
            self.log("抓取 + 翻译完成，检查无误后点「上传到 B 站」", "ok")

        self._run_bg(worker)

    def _fill_single(self, item):
        self.single_item = item
        self.single_name.setText(item.get("name", ""))
        self.single_title.setText(item.get("title_cn") or item.get("title_orig") or "")
        self.single_tags.setText(", ".join(item.get("tags") or []))
        self.single_desc.setPlainText(item.get("desc_cn") or item.get("desc_orig") or "")
        self.info_orig.setText(
            f"{item.get('channel', '')}\n原标题：{item.get('title_orig', '')}")
        thumb = item.get("thumbnail") or ""
        if thumb:
            def load():
                data = fetch_image(thumb, self.cfg.get("proxy", ""))
                if data:
                    self.cover_sig.emit(item.get("yt_id", ""), data)
            threading.Thread(target=load, daemon=True).start()

    def show_cover(self, yt_id, data):
        pix = pixmap_from_bytes(data, 260, 146)
        if pix:
            self.cover_label.setPixmap(pix)

    def _collect_single_item(self):
        if not self.single_item:
            return None
        item = dict(self.single_item)
        item["name"] = self.single_name.text().strip()
        item["title_cn"] = self.single_title.text().strip()
        item["tags"] = [t.strip() for t in self.single_tags.text().split(",") if t.strip()]
        item["desc_cn"] = self.single_desc.toPlainText()
        item["collection"] = collection_text(self.single_collection)
        item["collection_create"] = bool(self.single_col_create.isChecked())
        return item

    def do_download_only(self):
        item = self._collect_single_item()
        if not item:
            QMessageBox.warning(self, "提示", "先抓取视频信息")
            return

        def worker():
            vp, cp = pipeline.download_only(
                item, self.cfg,
                log=lambda m: self.log_sig.emit(m, "info"),
                progress=lambda p, pct, s: self.progress_sig.emit("", p, pct, s))
            self.downloaded = {"item": item, "video_path": vp, "cover_path": cp}
            self.preview_ready_sig.emit(self.downloaded)
            self.log("已下载，可点「播放预览」确认后再上传", "ok")

        self._run_bg(worker)

    def _on_preview_ready(self, data):
        self.btn_preview.setEnabled(True)

    def do_play_preview(self):
        if not self.downloaded:
            QMessageBox.information(self, "提示", "先点「下载（暂不发布）」")
            return
        path = self.downloaded.get("video_path")
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "提示", "本地视频文件不在了，请重新下载")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def do_upload_only(self):
        if self.cred is None:
            QMessageBox.warning(self, "提示", "请先扫码登录 B 站")
            return
        if not self.downloaded:
            QMessageBox.information(self, "提示", "先点「下载（暂不发布）」")
            return
        data = dict(self.downloaded)
        data["item"] = self._collect_single_item()

        def worker():
            item = data["item"]
            try:
                rec = pipeline.upload_only(
                    item, self.cfg, self.cred, data["video_path"], data["cover_path"],
                    log=lambda m: self.log_sig.emit(m, "info"),
                    progress=lambda p, pct, s: self.progress_sig.emit("", p, pct, s))
            except Exception as e:  # noqa: BLE001
                if self._is_rate_limited(e):
                    wait = int(self.cfg.get("rate_limit_pause_sec", 300) or 300)
                    self.log(f"B 站限制上传（{e}），{wait} 秒后可再试", "warn")
                    self._wait_rate_limit(wait, None)
                raise
            self.downloaded = None
            self.preview_ready_sig.emit({})
            self.log(f"上传成功: {rec.get('bv')} https://www.bilibili.com/video/{rec.get('bv')}", "ok")

        self._run_bg(worker)

    # ================= 批量搬运 =================

    def paste_urls(self):
        text = QApplication.clipboard().text().strip()
        if text:
            self.batch_urls.append(text)

    def _urls_from_text(self):
        urls = []
        for line in self.batch_urls.toPlainText().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            urls.append(line)
        return urls

    def do_prepare_batch(self):
        urls = self._urls_from_text()
        if not urls:
            QMessageBox.warning(self, "提示", "先粘贴至少一个 YouTube 链接")
            return
        self.batch_tree.setRowCount(0)
        self.items.clear()

        def worker():
            total = len(urls)
            for n, url in enumerate(urls, 1):
                self.log(f"抓取 {n}/{total}: {url}", "step")
                try:
                    item = pipeline.prepare(url, self.cfg,
                                            log=lambda m: self.log_sig.emit(m, "info"))
                except Exception as e:  # noqa: BLE001
                    self.log(f"抓取失败: {url} → {e}", "err")
                    item = {"yt_id": "", "url": url, "title_orig": "", "title_cn": "",
                            "name": "", "desc_cn": "", "tags": [], "error": str(e)}
                iid = self._new_iid("i")
                self.items[iid] = item
                self.item_ready_sig.emit(iid, item)
            self.log(f"抓取完成，共 {total} 条", "ok")

        self._run_bg(worker)

    def add_item_row(self, iid, item):
        tree = self.batch_tree if iid.startswith("i") else self.chk_tree
        store = self.items if iid.startswith("i") else self.chk_items
        if item.get("error"):
            status = "抓取失败"
        else:
            status = "就绪" if item.get("name") else "无作者信息"
        r = tree.rowCount()
        tree.insertRow(r)
        set_cell(tree, r, 0, "", check=True, checked=False, data=iid)
        set_cell(tree, r, 1, status)
        set_cell(tree, r, 2, item.get("name", ""))
        set_cell(tree, r, 3, item.get("title_cn", ""))
        set_cell(tree, r, 4, item.get("title_orig", ""))
        set_cell(tree, r, 5, item.get("url", ""))
        store[iid] = item

    def do_batch_upload(self):
        if self.cred is None:
            QMessageBox.warning(self, "提示", "请先扫码登录 B 站")
            return
        rows = checked_rows(self.batch_tree)
        if not rows:
            QMessageBox.warning(self, "提示", "先勾选要搬运的视频")
            return
        tasks = []
        for r in rows:
            iid = row_iid(self.batch_tree, r)
            item = self.items.get(iid)
            if not item or item.get("error"):
                continue
            tasks.append((iid, item))
        if not tasks:
            QMessageBox.warning(self, "提示", "勾选的条目都抓取失败了")
            return

        def worker():
            interval = max(0, int(self.cfg.get("upload_interval", 0) or 0))
            total = len(tasks)
            for idx, (iid, item) in enumerate(tasks):
                name = (item.get("title_orig") or "")[:40]
                self.status_sig.emit(iid, "搬运中")
                self.progress_sig.emit(iid, "准备", 0, "")
                try:
                    item = dict(item)
                    item["collection"] = (self.cfg.get("collection") or "").strip()
                    item["collection_create"] = bool(self.cfg.get("collection_create"))
                    rec = pipeline.execute(
                        item, self.cfg, self.cred,
                        log=lambda m: self.log_sig.emit(m, "info"),
                        progress=lambda p, pct, s: self.progress_sig.emit(iid, p, pct, s))
                    self.status_sig.emit(iid, "已上传")
                    self.log(f"完成 {idx + 1}/{total}: {rec.get('bv')} "
                             f"https://www.bilibili.com/video/{rec.get('bv')}", "ok")
                except Exception as e:  # noqa: BLE001
                    if self._is_rate_limited(e):
                        wait = int(self.cfg.get("rate_limit_pause_sec", 300) or 300)
                        self.log(f"B 站限制上传（{e}），暂停 {wait} 秒后重试本条", "warn")
                        self.status_sig.emit(iid, "限流等待中")
                        self._wait_rate_limit(wait, None)
                        try:
                            rec = pipeline.execute(
                                item, self.cfg, self.cred,
                                log=lambda m: self.log_sig.emit(m, "info"),
                                progress=lambda p, pct, s: self.progress_sig.emit(iid, p, pct, s))
                            self.status_sig.emit(iid, "已上传")
                            self.log(f"限流恢复后成功: {rec.get('bv')}", "ok")
                        except Exception as e2:  # noqa: BLE001
                            self.status_sig.emit(iid, "失败")
                            self.log(f"失败: {name}: {e2}", "err")
                    else:
                        self.status_sig.emit(iid, "失败")
                        self.log(f"失败: {name}: {e}", "err")
                if interval > 0 and idx < total - 1:
                    self.log(f"等待 {interval} 秒后继续（防上传过快）…", "muted")
                    if not self._sleep_interruptible(interval):
                        break
            self.log("批量搬运结束", "ok")

        self._run_bg(worker, exclusive=False)

    # ================= 检查更新 =================

    def do_check_channels(self):
        self.log("开始检查所有启用的频道…", "step")
        self.chk_items.clear()
        self.chk_tree.setRowCount(0)
        self.chk_gen += 1
        gen = self.chk_gen

        def worker():
            new_items = pipeline.check_channels(
                self.cfg, cred=self.cred,
                log=lambda m: self.log_sig.emit(m, "info"))
            for v in new_items:
                if gen != self.chk_gen:
                    return
                item = {
                    "yt_id": v.get("id", ""),
                    "url": v.get("url", ""),
                    "title_orig": v.get("title", ""),
                    "title_cn": "",
                    "name": v.get("channel_name", ""),
                    "desc_cn": "",
                    "tags": list(self.cfg.get("tags") or []),
                }
                iid = self._new_iid("c")
                self.chk_items[iid] = item
                self.item_ready_sig.emit(iid, item)
            self.log(f"检查完成，共 {len(new_items)} 条新视频", "ok")

        self._run_bg(worker)

    def add_chk_to_tasklist(self):
        rows = checked_rows(self.chk_tree)
        if not rows:
            QMessageBox.warning(self, "提示", "先勾选要加入任务队列的视频")
            return
        self._show_queue_window()

        def worker():
            for r in rows:
                iid = row_iid(self.chk_tree, r)
                item = self.chk_items.get(iid, {})
                if not item.get("url"):
                    continue
                self.log(f"抓取翻译: {item.get('title_orig', '')[:40]}", "step")
                try:
                    prepared = pipeline.prepare(
                        item["url"], self.cfg,
                        log=lambda m: self.log_sig.emit(m, "info"))
                except Exception as e:  # noqa: BLE001
                    self.log(f"抓取失败: {e}", "err")
                    continue
                self.task_add_sig.emit(prepared)
            self.log("已加入任务队列，可在「任务队列」里逐条检查后发布", "ok")

        self._run_bg(worker, exclusive=False)

    def do_auto_upload(self):
        if self.cred is None:
            QMessageBox.warning(self, "提示", "请先扫码登录 B 站")
            return
        rows = checked_rows(self.chk_tree)
        if not rows:
            QMessageBox.warning(self, "提示", "先勾选要搬运的视频")
            return

        def worker():
            interval = max(0, int(self.cfg.get("upload_interval", 0) or 0))
            total = len(rows)
            for idx, r in enumerate(rows):
                iid = row_iid(self.chk_tree, r)
                item = self.chk_items.get(iid, {})
                if not item.get("url"):
                    continue
                self.status_sig.emit(iid, "抓取翻译中")
                try:
                    it = pipeline.prepare(item["url"], self.cfg,
                                          log=lambda m: self.log_sig.emit(m, "info"))
                    self.status_sig.emit(iid, "搬运中")
                    rec = pipeline.execute(
                        it, self.cfg, self.cred,
                        log=lambda m: self.log_sig.emit(m, "info"),
                        progress=lambda p, pct, s: self.progress_sig.emit(iid, p, pct, s))
                    self.status_sig.emit(iid, "已上传")
                    self.log(f"完成: {rec.get('bv')} "
                             f"https://www.bilibili.com/video/{rec.get('bv')}", "ok")
                except Exception as e:  # noqa: BLE001
                    self.status_sig.emit(iid, "失败")
                    self.log(f"失败: {e}", "err")
                if interval > 0 and idx < total - 1:
                    if not self._sleep_interruptible(interval):
                        break
            self.log("检查更新搬运结束", "ok")

        self._run_bg(worker, exclusive=False)

    def _schedule_auto_check(self):
        hours = int(self.cfg.get("check_interval_hours", 0) or 0)
        if hours > 0:
            QTimer.singleShot(hours * 3600 * 1000, self._auto_check_tick)

    def _auto_check_tick(self):
        try:
            self.do_check_channels()
        finally:
            self._schedule_auto_check()

    # ================= 按频道搬运 =================

    def refresh_channel_chips(self):
        while self.chv_chips.count():
            item = self.chv_chips.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        for ch in self.cfg.get("channels", []):
            if not ch.get("enabled", True):
                continue
            btn = QPushButton(ch.get("name", "?"))
            btn.setObjectName("chip")
            url = ch.get("url", "")
            btn.clicked.connect(lambda _=False, u=url: self.use_channel(u))
            self.chv_chips.addWidget(btn)
        if not self.cfg.get("channels"):
            tip = QLabel("还没有频道，去「作者频道」添加")
            tip.setObjectName("hint")
            self.chv_chips.addWidget(tip)

    def use_channel(self, url):
        self.chv_url.setText(url)
        self.do_list_channel_videos()

    def do_list_channel_videos(self):
        url = self.chv_url.text().strip()
        if not url:
            QMessageBox.warning(self, "提示", "先填频道链接，或点上面的频道标签")
            return
        self.log(f"获取频道视频（拉取全部视频，频道大了会慢一些）: {url}", "step")
        # 清空旧列表必须在主线程做（放后台线程里不会执行）
        self.chv_items.clear()
        self.chv_tree.setRowCount(0)
        self.chv_gen += 1
        gen = self.chv_gen

        def worker():
            uploaded = set()
            if self.cred is not None:
                try:
                    uploaded = bili.list_uploaded_yt_ids(self.cred)
                    self.log(f"B 站已投稿识别完成：{len(uploaded)} 个视频按「已搬运」处理", "muted")
                except Exception as e:  # noqa: BLE001
                    self.log(f"读取 B 站已投稿列表失败（不影响继续）: {e}", "warn")
            else:
                self.log("未登录 B 站，只按本地搬运记录判断是否已搬运", "warn")
            videos = youtube.channel_videos(
                url, self.cfg.get("proxy", ""), self.cfg.get("yt_cookies_file", ""),
                max_n=0, cookies_from_browser=self.cfg.get("yt_cookies_from_browser", ""))
            handled_n = 0
            for v in videos:
                if gen != self.chv_gen:
                    return
                vid = v.get("id", "")
                handled = self._record_handled(vid) or (vid in uploaded)
                if handled:
                    handled_n += 1
                iid = self._new_iid("v")
                item = {
                    "yt_id": vid,
                    "url": v.get("url", ""),
                    "title_orig": v.get("title", ""),
                    "uploader": v.get("uploader", ""),
                    "handled": handled,
                }
                self.chv_items[iid] = item
                self.chv_ready_sig.emit(iid, item)
            self.log(f"频道视频获取完成，共 {len(videos)} 条（已搬运 {handled_n} 条）", "ok")
            pending = []
            for v in videos:
                vid = v.get("id", "")
                if vid and not self.chv_dates.get(vid):
                    pending.append((vid, v.get("url") or
                                    f"https://www.youtube.com/watch?v={vid}"))
            if gen != self.chv_gen:
                return
            if pending:
                self.log(f"正在补全发布时间（{len(pending)} 条，后台并发）…", "step")
                urls = [u for _, u in pending]
                dates = youtube.video_upload_dates(
                    urls, self.cfg.get("proxy", ""),
                    self.cfg.get("yt_cookies_file", ""),
                    cookies_from_browser=self.cfg.get("yt_cookies_from_browser", ""),
                    workers=4,
                    progress_cb=lambda d, t: self.log_sig.emit(
                        f"发布时间 {d}/{t}", "muted"))
                url2vid = {u: vid for vid, u in pending}
                for iid, it in list(self.chv_items.items()):
                    vid = it.get("yt_id")
                    u = it.get("url")
                    day = dates.get(u, "")
                    if day:
                        self.chv_dates[vid] = day
                        self.chv_date_sig.emit(iid, day)
                self._save_chv_dates()
                self.log("发布时间补全完成", "ok")

        self._run_bg(worker, exclusive=False)

    def _add_chv_row(self, iid, item):
        tree = self.chv_tree
        r = tree.rowCount()
        tree.insertRow(r)
        handled = bool(item.get("handled"))
        if handled:
            set_cell(tree, r, 0, "", data=iid)
        else:
            set_cell(tree, r, 0, "", check=True, checked=False, data=iid)
        thumb = QLabel("…")
        thumb.setObjectName("taskCover")
        thumb.setFixedSize(120, 68)
        thumb.setAlignment(Qt.AlignCenter)
        tree.setCellWidget(r, 1, thumb)
        set_cell(tree, r, 2, "✗ 已搬运" if handled else "✓ 待搬运")
        if handled:
            tree.item(r, 2).setForeground(QColor("#8a919f"))
        else:
            tree.item(r, 2).setForeground(QColor("#2fa84f"))
        date_txt = self.chv_dates.get(item.get("yt_id", ""), "")
        set_cell(tree, r, 3, self._fmt_date(date_txt) if date_txt else "…")
        set_cell(tree, r, 4, item.get("title_orig", ""))
        default_col = collection_text(self.chv_collection)
        stored = self.chv_items.get(iid)
        if isinstance(stored, dict):
            stored["col_default"] = default_col
        combo = make_collection_combo(self.collections, default_col)
        tree.setCellWidget(r, 5, combo)
        set_cell(tree, r, 6, item.get("url", ""))
        tree.setRowHeight(r, 74)

        self._apply_chv_filter(self.chv_filter.currentText())

        yt_id = item.get("yt_id", "")
        if yt_id:
            def load():
                data = fetch_image(f"https://i.ytimg.com/vi/{quote(yt_id)}/mqdefault.jpg",
                                   self.cfg.get("proxy", ""))
                if data:
                    self.chv_thumb_sig.emit(iid, data)
            threading.Thread(target=load, daemon=True).start()

    @staticmethod
    def _record_handled(vid):
        try:
            rec = records.get(vid) or {}
        except Exception:  # noqa: BLE001
            return False
        if rec.get("status") in ("uploaded", "skipped"):
            return True
        if rec.get("status") == "failed" and "mark() got multiple values" in (rec.get("error") or ""):
            return True
        return False

    def _load_chv_dates(self):
        try:
            p = os.path.join(cfgmod.DATA_DIR, "chv_dates.json")
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:  # noqa: BLE001
            return {}

    def _save_chv_dates(self):
        try:
            os.makedirs(cfgmod.DATA_DIR, exist_ok=True)
            p = os.path.join(cfgmod.DATA_DIR, "chv_dates.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(self.chv_dates, f, ensure_ascii=False)
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def _fmt_date(day):
        d = str(day or "")
        if len(d) == 8 and d.isdigit():
            return f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        return d

    def _set_chv_date(self, iid, day):
        for r in range(self.chv_tree.rowCount()):
            if row_iid(self.chv_tree, r) != iid:
                continue
            it = self.chv_tree.item(r, 3)
            if it is not None:
                it.setText(self._fmt_date(day))
            break

    def _set_chv_thumb(self, iid, data):
        for r in range(self.chv_tree.rowCount()):
            if row_iid(self.chv_tree, r) != iid:
                continue
            w = self.chv_tree.cellWidget(r, 1)
            if isinstance(w, QLabel):
                pix = pixmap_from_bytes(data, 120, 68)
                if pix:
                    w.setPixmap(pix)
            break

    def _on_chv_collection_changed(self, text=None):
        """顶部合集变了：只同步那些还没被手动改过的行。"""
        new = collection_text(self.chv_collection)
        for r in range(self.chv_tree.rowCount()):
            iid = row_iid(self.chv_tree, r)
            item = self.chv_items.get(iid) if iid else None
            combo = self.chv_tree.cellWidget(r, 5)
            if item is None or not isinstance(combo, QComboBox):
                continue
            if collection_text(combo) != item.get("col_default", ""):
                continue  # 手动改过的不覆盖
            idx = 0 if not new else combo.findText(new)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            item["col_default"] = new

    def _refresh_chv_filter(self):
        self._apply_chv_filter(self.chv_filter.currentText())

    def _apply_chv_filter(self, mode):
        for r in range(self.chv_tree.rowCount()):
            iid = row_iid(self.chv_tree, r)
            item = self.chv_items.get(iid, {}) if iid else {}
            handled = bool(item.get("handled"))
            if mode == "未搬运":
                hide = handled
            elif mode == "已搬运":
                hide = not handled
            else:
                hide = False
            self.chv_tree.setRowHidden(r, hide)

    def add_chv_to_tasklist(self):
        rows = checked_rows(self.chv_tree)
        if not rows:
            QMessageBox.warning(self, "提示", "先勾选要加入任务队列的视频")
            return
        self._show_queue_window()
        col_create = bool(self.chv_col_create.isChecked())
        tasks = []
        for r in rows:
            iid = row_iid(self.chv_tree, r)
            if not iid:
                continue
            item = self.chv_items.get(iid, {})
            if item.get("handled"):
                continue
            combo = self.chv_tree.cellWidget(r, 5)
            tasks.append((item, collection_text(combo)))

        def worker():
            for item, col in tasks:
                self.log(f"抓取翻译: {item.get('title_orig', '')[:40]}", "step")
                try:
                    prepared = pipeline.prepare(
                        item["url"], self.cfg,
                        log=lambda m: self.log_sig.emit(m, "info"))
                except Exception as e:  # noqa: BLE001
                    prepared = {
                        "yt_id": item.get("yt_id", ""), "url": item.get("url", ""),
                        "title_orig": item.get("title_orig", ""), "title_cn": "",
                        "name": item.get("uploader", ""), "desc_cn": "",
                        "tags": [], "error": str(e),
                    }
                    self.log(f"抓取失败（仍加入队列，可稍后重试）: {e}", "warn")
                prepared["collection"] = col
                prepared["collection_create"] = col_create
                self.task_add_sig.emit(prepared)
            self.log("已加入任务队列，可在「任务队列」里逐条检查后发布", "ok")

        self._run_bg(worker, exclusive=False)

    def do_batch_upload_from_channel(self):
        if self.cred is None:
            QMessageBox.warning(self, "提示", "请先扫码登录 B 站")
            return
        rows = checked_rows(self.chv_tree)
        if not rows:
            QMessageBox.warning(self, "提示", "先勾选要搬运的视频")
            return
        col_create = bool(self.chv_col_create.isChecked())
        tasks = []
        for r in rows:
            iid = row_iid(self.chv_tree, r)
            if not iid:
                continue
            item = dict(self.chv_items.get(iid, {}))
            if item.get("handled"):
                continue
            combo = self.chv_tree.cellWidget(r, 4)
            item["collection"] = collection_text(combo)
            item["collection_create"] = col_create
            tasks.append((iid, item))
        if not tasks:
            QMessageBox.warning(self, "提示", "勾选的都是已搬运的条目")
            return

        def worker():
            interval = max(0, int(self.cfg.get("upload_interval", 0) or 0))
            total = len(tasks)
            for idx, (iid, item) in enumerate(tasks):
                name = item.get("title_orig", "")[:40]
                self.status_sig.emit(iid, "抓取翻译中")
                try:
                    it = pipeline.prepare(item["url"], self.cfg,
                                          log=lambda m: self.log_sig.emit(m, "info"))
                    it["collection"] = item.get("collection", "")
                    it["collection_create"] = item.get("collection_create", False)
                    self.status_sig.emit(iid, "搬运中")
                    rec = pipeline.execute(
                        it, self.cfg, self.cred,
                        log=lambda m: self.log_sig.emit(m, "info"),
                        progress=lambda p, pct, s: self.progress_sig.emit(iid, p, pct, s))
                    self.status_sig.emit(iid, "已上传")
                    self.chv_items[iid]["handled"] = True
                    self.log(f"完成 {idx + 1}/{total}: {rec.get('bv')} "
                             f"https://www.bilibili.com/video/{rec.get('bv')}", "ok")
                except Exception as e:  # noqa: BLE001
                    if self._is_rate_limited(e):
                        wait = int(self.cfg.get("rate_limit_pause_sec", 300) or 300)
                        self.log(f"B 站限制上传（{e}）", "warn")
                        self.log(f"先暂停 {wait} 秒；已下载的视频会保留，稍后重新点「搬运选中项」即可，不会重复下载", "warn")
                        self.status_sig.emit(iid, "限流等待中")
                        self._wait_rate_limit(wait, None)
                        self.log("本轮剩余视频先停下，等限制解除后再继续", "warn")
                        break
                    self.status_sig.emit(iid, "失败")
                    self.log(f"失败: {name}: {e}", "err")
                if interval > 0 and idx < total - 1:
                    self.log(f"等待 {interval} 秒后继续（防上传过快）…", "muted")
                    if not self._sleep_interruptible(interval):
                        break
            self.chv_filter_refresh_sig.emit()
            self.log_sig.emit("频道搬运结束", "ok")

        self._run_bg(worker, exclusive=False)

    # ================= 作者频道 =================

    def refresh_channel_tree(self):
        self.ch_tree.clear()
        for ch in self.cfg.get("channels", []):
            it = QTreeWidgetItem([ch.get("name", ""), ch.get("url", ""),
                                  "✓" if ch.get("enabled", True) else "—"])
            self.ch_tree.addTopLevelItem(it)
        self.refresh_channel_chips()

    def _sel_channel(self):
        items = self.ch_tree.selectedItems()
        if not items:
            QMessageBox.warning(self, "提示", "先在列表里选中一个频道")
            return None
        return self.ch_tree.indexOfTopLevelItem(items[0])

    def channel_add(self):
        name, ok = QInputDialog.getText(self, "添加频道", "社区名（B 站标题前缀）:")
        if not ok or not name.strip():
            return
        url, ok = QInputDialog.getText(
            self, "添加频道", "频道链接（@handle / /channel/UC… / 主页）:")
        if not ok or not url.strip():
            return
        self.cfg.setdefault("channels", []).append(
            {"name": name.strip(), "url": url.strip(), "enabled": True})
        cfgmod.save_config(self.cfg)
        self.refresh_channel_tree()
        self.log(f"已添加频道 {name.strip()}", "ok")

    def channel_edit(self):
        idx = self._sel_channel()
        if idx is None:
            return
        ch = self.cfg["channels"][idx]
        name, ok = QInputDialog.getText(self, "编辑频道", "社区名:", text=ch.get("name", ""))
        if not ok or not name.strip():
            return
        url, ok = QInputDialog.getText(self, "编辑频道", "频道链接:", text=ch.get("url", ""))
        if not ok or not url.strip():
            return
        ch["name"] = name.strip()
        ch["url"] = url.strip()
        cfgmod.save_config(self.cfg)
        self.refresh_channel_tree()

    def channel_del(self):
        idx = self._sel_channel()
        if idx is None:
            return
        ch = self.cfg["channels"][idx]
        if QMessageBox.question(self, "确认", f"删除频道「{ch.get('name')}」？") != QMessageBox.Yes:
            return
        del self.cfg["channels"][idx]
        cfgmod.save_config(self.cfg)
        self.refresh_channel_tree()

    # ================= 设置 =================

    def save_settings(self):
        try:
            for key, w in self.s_fields.items():
                if isinstance(w, QComboBox):
                    val = w.currentData()
                else:
                    val = w.text().strip()
                if key.startswith("translate."):
                    _, sub = key.split(".", 1)
                    self.cfg.setdefault("translate", {})[sub] = val
                else:
                    self.cfg[key] = val
            for key, w in self.s_bools.items():
                self.cfg[key] = bool(w.isChecked())
            self.cfg["tid"] = int(self.tid_combo.currentData() or 136)
            self.cfg["tags"] = [t.strip() for t in str(self.cfg.get("tags", "")).split(",")
                                if t.strip()]
            for k in ("delay_hours", "max_new_per_channel", "upload_interval",
                      "rate_limit_pause_sec", "check_interval_hours"):
                try:
                    self.cfg[k] = int(float(self.cfg.get(k, 0) or 0))
                except (TypeError, ValueError):
                    self.cfg[k] = 0
            cfgmod.save_config(self.cfg)
            self.log(f"设置已保存，当前分区 tid={self.cfg['tid']}", "ok")
            QMessageBox.information(self, "设置", "已保存")
            self._schedule_auto_check()
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "保存失败", str(e))

    def export_cookies(self):
        def worker():
            self.log("正在从 Edge 读取 cookies（请先完全关闭 Edge）…", "step")
            path = youtube.export_browser_cookies(
                "edge", self.cfg.get("yt_cookies_file") or os.path.join(cfgmod.ROOT, "cookies.txt"))
            self.cfg["yt_cookies_file"] = path
            cfgmod.save_config(self.cfg)
            self.log(f"cookies 已导出: {path}", "ok")

        self._run_bg(worker)

    def clear_local_videos(self):
        d = cfgmod.DOWNLOAD_DIR
        if QMessageBox.question(self, "确认", f"清空 {d} 下的所有视频文件？") != QMessageBox.Yes:
            return
        n = 0
        if os.path.isdir(d):
            for name in os.listdir(d):
                p = os.path.join(d, name)
                try:
                    if os.path.isfile(p):
                        os.remove(p)
                        n += 1
                except OSError:
                    pass
        self.log(f"已清理 {n} 个本地文件", "ok")

    # ================= 合集 =================

    def refresh_collections(self):
        if self.cred is None:
            QMessageBox.warning(self, "提示", "请先扫码登录 B 站")
            return

        def worker():
            self.log("刷新合集列表…", "step")
            items = bili.list_collections(self.cred)
            self.collections_sig.emit(items or [])
            self.log(f"合集列表已更新，共 {len(items or [])} 个", "ok")

        self._run_bg(worker, exclusive=False)

    def _fill_collections(self, items):
        names = []
        for it in items:
            if isinstance(it, dict):
                names.append(it.get("title") or it.get("name") or "")
            else:
                names.append(str(it))
        self.collections = [n for n in names if n]
        self._populate_collection_combo(self.single_collection)
        self._populate_collection_combo(self.chv_collection)
        for card in self.task_cards.values():
            cur = card.combo.currentText()
            card.combo.blockSignals(True)
            card.combo.clear()
            card.combo.addItem("（不添加合集）")
            for n in self.collections:
                card.combo.addItem(n)
            idx = card.combo.findText(cur)
            if idx >= 0:
                card.combo.setCurrentIndex(idx)
            card.combo.blockSignals(False)

    def _populate_collection_combo(self, combo):
        cur = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("（不添加合集）")
        for n in self.collections:
            combo.addItem(n)
        idx = combo.findText(cur)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        combo.blockSignals(False)

    def add_collection_name(self, combo):
        name, ok = QInputDialog.getText(self, "添加合集", "合集名（B 站没有且勾了自动创建时会新建）:")
        if ok and name.strip():
            if name.strip() not in self.collections:
                self.collections.append(name.strip())
            combo.addItem(name.strip())
            combo.setCurrentText(name.strip())
            self.log(f"已加入合集候选: {name.strip()}（投稿时若不存在按勾选项处理）", "info")

    # ================= 任务队列窗口 =================

    def _ensure_queue_window(self):
        if self.queue_win is not None:
            return self.queue_win
        dlg = QDialog(self)
        dlg.setWindowTitle("任务队列")
        dlg.resize(960, 700)
        dlg.setMinimumSize(780, 560)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel("任务队列")
        title.setObjectName("pageTitle")
        head.addWidget(title)
        self.queue_count_label = QLabel("0 条")
        self.queue_count_label.setObjectName("hint")
        head.addWidget(self.queue_count_label)
        head.addStretch(1)
        self.btn_start_queue = QPushButton("▶ 开始队列")
        self.btn_start_queue.setObjectName("primary")
        head.addWidget(self.btn_start_queue)
        self.btn_pause_queue = QPushButton("⏸ 暂停")
        self.btn_pause_queue.setEnabled(False)
        head.addWidget(self.btn_pause_queue)
        self.btn_stop_queue = QPushButton("⏹ 停止")
        self.btn_stop_queue.setObjectName("danger")
        self.btn_stop_queue.setEnabled(False)
        head.addWidget(self.btn_stop_queue)
        v.addLayout(head)

        row2 = QHBoxLayout()
        b_all = QPushButton("全选")
        b_all.clicked.connect(lambda: self.toggle_all_tasks(True))
        row2.addWidget(b_all)
        b_none = QPushButton("全不选")
        b_none.clicked.connect(lambda: self.toggle_all_tasks(False))
        row2.addWidget(b_none)
        row2.addStretch(1)
        self.queue_interval_label = QLabel("")
        self.queue_interval_label.setObjectName("hint")
        row2.addWidget(self.queue_interval_label)
        row2.addWidget(QLabel("定时开始:"))
        self.queue_schedule_time = QLineEdit()
        self.queue_schedule_time.setPlaceholderText("HH:MM")
        self.queue_schedule_time.setFixedWidth(80)
        row2.addWidget(self.queue_schedule_time)
        self.queue_schedule_enable = QCheckBox("启用")
        row2.addWidget(self.queue_schedule_enable)
        v.addLayout(row2)

        self.queue_status_label = QLabel("状态：空闲")
        self.queue_status_label.setObjectName("muted")
        v.addWidget(self.queue_status_label)
        self.queue_progress = QProgressBar()
        self.queue_progress.setRange(0, 100)
        self.queue_progress.setValue(0)
        self.queue_progress.setTextVisible(False)
        self.queue_progress.setFixedHeight(6)
        v.addWidget(self.queue_progress)
        tip = QLabel("勾选任务 → 点「开始队列」逐个发布。暂停会在当前视频处理完后生效；"
                     "遇到 B 站限流会自动等待后再试同一条。")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        v.addWidget(tip)

        self.queue_scroll = QScrollArea()
        self.queue_scroll.setWidgetResizable(True)
        self.queue_scroll.setFrameShape(QFrame.NoFrame)
        self.queue_container = QWidget()
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setContentsMargins(0, 0, 6, 0)
        self.queue_layout.setSpacing(10)
        self.queue_layout.addStretch(1)
        self.queue_scroll.setWidget(self.queue_container)
        v.addWidget(self.queue_scroll, 1)

        self.btn_start_queue.clicked.connect(self.do_start_queue)
        self.btn_pause_queue.clicked.connect(self.toggle_pause_queue)
        self.btn_stop_queue.clicked.connect(self.stop_queue)

        self.queue_win = dlg
        return dlg

    def _show_queue_window(self):
        dlg = self._ensure_queue_window()
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def add_to_queue(self, item):
        self._ensure_queue_window()
        iid = self._new_iid("q")
        self.task_items[iid] = dict(item)
        card = TaskCard(iid, item, self.collections)
        card.edit_requested.connect(self.edit_task_item)
        card.remove_requested.connect(self.remove_task)
        self.task_cards[iid] = card
        self.queue_layout.insertWidget(self.queue_layout.count() - 1, card)
        self._update_queue_count()
        cover = item.get("thumbnail") or ""
        if not cover and item.get("yt_id"):
            cover = f"https://i.ytimg.com/vi/{quote(item['yt_id'])}/mqdefault.jpg"
        if cover:
            def load():
                data = fetch_image(cover, self.cfg.get("proxy", ""))
                if data:
                    self.task_cover_sig.emit(iid, data)
            threading.Thread(target=load, daemon=True).start()
        else:
            card.set_cover(None)
        return iid

    def _on_task_add(self, item):
        self.add_to_queue(item)
        self.queue_status_sig.emit(f"状态：空闲（队列 {len(self.task_items)} 条）")

    def _set_task_cover(self, iid, data):
        card = self.task_cards.get(iid)
        if card is not None:
            card.set_cover(data)

    def edit_task_item(self, iid):
        item = self.task_items.get(iid)
        card = self.task_cards.get(iid)
        if item is None or card is None:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("编辑任务")
        v = QVBoxLayout(dlg)
        v.setContentsMargins(18, 16, 18, 14)
        v.setSpacing(8)
        v.addWidget(QLabel("标签（逗号分隔）"))
        tags = QLineEdit(", ".join(item.get("tags") or self.cfg.get("tags") or []))
        v.addWidget(tags)
        v.addWidget(QLabel("简介"))
        desc = QTextEdit()
        desc.setMinimumHeight(200)
        desc.setPlainText(item.get("desc_cn") or item.get("desc_orig") or "")
        v.addWidget(desc, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        ok = QPushButton("保存")
        ok.setObjectName("primary")
        cancel = QPushButton("取消")
        row.addWidget(cancel)
        row.addWidget(ok)
        v.addLayout(row)
        cancel.clicked.connect(dlg.reject)

        def save():
            item["tags"] = [t.strip() for t in tags.text().split(",") if t.strip()]
            item["desc_cn"] = desc.toPlainText()
            dlg.accept()

        ok.clicked.connect(save)
        dlg.exec()

    def remove_task(self, iid, force=False):
        card = self.task_cards.get(iid)
        if card is None:
            return
        if (not force) and self.queue_running and self.queue_stop is False \
                and self._current_iid == iid:
            QMessageBox.information(self, "提示", "这条正在处理，等它完成后再移除")
            return
        self.task_cards.pop(iid, None)
        self.task_items.pop(iid, None)
        self.queue_layout.removeWidget(card)
        card.deleteLater()
        self._update_queue_count()
        self.queue_status_sig.emit(f"状态：空闲（队列 {len(self.task_items)} 条）")

    def toggle_all_tasks(self, on):
        for card in self.task_cards.values():
            card.set_checked(on)

    def _update_queue_count(self):
        if self.queue_win is not None:
            self.queue_count_label.setText(f"{len(self.task_items)} 条")

    def _queue_tasks(self):
        tasks = []
        for iid, item in self.task_items.items():
            card = self.task_cards.get(iid)
            if card is None or not card.is_checked():
                continue
            vals = card.values()
            it = dict(item)
            it["title_cn"] = vals["title_cn"] or it.get("title_cn") or it.get("title_orig", "")
            it["name"] = vals["name"] or it.get("name", "")
            it["collection"] = vals["collection"]
            it["collection_create"] = bool(self.cfg.get("collection_create"))
            tasks.append((iid, it))
        return tasks

    def _set_queue_status(self, text):
        if self.queue_win is not None:
            self.queue_status_label.setText(text)

    def do_start_queue(self):
        if self.cred is None:
            QMessageBox.warning(self, "提示", "请先扫码登录 B 站")
            return
        if self.queue_running:
            QMessageBox.information(self, "提示", "队列正在运行中")
            return
        tasks = self._queue_tasks()
        if not tasks:
            QMessageBox.warning(self, "提示", "没有勾选要发布的任务")
            return
        self.queue_pause_event.set()
        self.queue_stop = False
        self.queue_running = True
        self.queue_total = len(tasks)
        self.queue_done = 0
        self._current_iid = ""
        interval = max(0, int(self.cfg.get("upload_interval", 0) or 0))
        if self.queue_win is not None:
            self.btn_pause_queue.setEnabled(True)
            self.btn_pause_queue.setText("⏸ 暂停")
            self.btn_stop_queue.setEnabled(True)
            self.btn_start_queue.setEnabled(False)
            self.queue_interval_label.setText(f"上传间隔 {interval} 秒" if interval else "上传间隔 0（不限速）")
            self.queue_progress.setValue(0)
        self._set_queue_status(f"状态：运行中（0/{len(tasks)}）")
        threading.Thread(target=self._queue_worker, args=(tasks,), daemon=True).start()

    def _queue_worker(self, tasks):
        interval = max(0, int(self.cfg.get("upload_interval", 0) or 0))
        total = len(tasks)
        idx = 0
        done = 0
        try:
            while idx < total:
                iid, item = tasks[idx]
                # 暂停点：处理完当前条后在这里等待
                while not self.queue_pause_event.wait(0.2):
                    if self.queue_stop:
                        break
                if self.queue_stop:
                    self.log_sig.emit("队列已停止", "muted")
                    break
                self._current_iid = iid
                name = (item.get("title_cn") or item.get("title_orig") or "")[:30]
                self.queue_status_sig.emit(f"状态：运行中（{idx + 1}/{total}）· {name}")
                self.task_state_sig.emit(iid, "running", "准备中…", 0)
                attempt = 0
                while True:
                    attempt += 1
                    try:
                        self.log_sig.emit(
                            f"▶ 处理 {idx + 1}/{total}：{item.get('title_orig', '')[:40]}", "step")
                        rec = pipeline.execute(
                            item, self.cfg, self.cred,
                            log=lambda m: self.log_sig.emit(m, "info"),
                            progress=lambda p, pct, s: self.progress_sig.emit(iid, p, pct, s))
                        self.log_sig.emit(
                            f"完成: {rec.get('bv')} https://www.bilibili.com/video/{rec.get('bv')}", "ok")
                        self.task_state_sig.emit(iid, "ok", "已完成", 100)
                        self.task_done_sig.emit(iid)
                        done += 1
                        idx += 1
                        break
                    except Exception as e:  # noqa: BLE001
                        if self._is_rate_limited(e):
                            wait = int(self.cfg.get("rate_limit_pause_sec", 300) or 300)
                            self.log_sig.emit(f"⛔ 检测到 B 站限流/拦截：{e}", "warn")
                            self.log_sig.emit(
                                f"任务已自动暂停，{wait} 秒后重试本条"
                                f"（可在队列窗口点「立即继续」跳过等待）", "warn")
                            self.task_state_sig.emit(iid, "warn", "限流等待中…", 0)
                            resumed = self._wait_rate_limit(wait, iid)
                            if self.queue_stop:
                                break
                            if resumed:
                                if attempt >= 3:
                                    self.log_sig.emit(
                                        "连续 3 次被限流，本条先标记失败，稍后可在队列里重新开始", "err")
                                    self.task_state_sig.emit(iid, "err", "限流失败", 0)
                                    idx += 1
                                    break
                                self.log_sig.emit("限流等待结束，重试本条任务…", "step")
                                continue
                            continue
                        self.log_sig.emit(
                            f"✗ 失败: {item.get('title_orig', '')[:40]}: {e}", "err")
                        self.task_state_sig.emit(iid, "err", "失败", 0)
                        idx += 1
                        break
                if self.queue_stop:
                    break
                if interval > 0 and idx < total:
                    self.log_sig.emit(f"等待 {interval} 秒后继续（防上传过快）…", "muted")
                    if not self._sleep_interruptible(interval):
                        self.log_sig.emit("队列已停止", "muted")
                        break
        finally:
            self.queue_running = False
            self.queue_stop = False
            self.queue_pause_event.set()
            self._in_rate_wait = False
            self._current_iid = ""
            self.queue_done_sig.emit(f"状态：空闲（本次完成 {done} 条）")

    def _wait_rate_limit(self, seconds, iid=None):
        """限流等待：可被「立即继续」或「停止」打断，期间刷新倒计时。"""
        self._in_rate_wait = True
        self._rate_resume.clear()
        deadline = time.time() + max(1, int(seconds))
        try:
            while True:
                if self.queue_stop:
                    return False
                left = int(deadline - time.time())
                if left <= 0:
                    return True
                if self._rate_resume.wait(0.5):
                    self.log_sig.emit("已提前结束限流等待", "info")
                    return True
                self.queue_status_sig.emit(
                    f"状态：B 站限流，剩余 {left // 60:02d}:{left % 60:02d} 后自动继续")
                if iid:
                    self.task_state_sig.emit(iid, "warn", f"限流等待 {left // 60:02d}:{left % 60:02d}", 0)
        finally:
            self._in_rate_wait = False

    def _sleep_interruptible(self, seconds):
        end = time.time() + max(0, seconds)
        while time.time() < end:
            if self.queue_stop:
                return False
            time.sleep(0.2)
        return True

    def toggle_pause_queue(self):
        if not self.queue_running:
            return
        if self._in_rate_wait:
            self._rate_resume.set()
            self.log_sig.emit("已跳过限流等待，立即重试", "warn")
            return
        if self.queue_pause_event.is_set():
            self.queue_pause_event.clear()
            if self.queue_win is not None:
                self.btn_pause_queue.setText("▶ 恢复")
            self._set_queue_status("状态：已暂停（当前视频处理完后不再继续）")
            self.log_sig.emit("队列已暂停（当前视频处理完后不再继续）", "warn")
        else:
            self.queue_pause_event.set()
            if self.queue_win is not None:
                self.btn_pause_queue.setText("⏸ 暂停")
            self._set_queue_status("状态：运行中")
            self.log_sig.emit("队列已恢复", "ok")

    def stop_queue(self):
        self.queue_stop = True
        self.queue_pause_event.set()
        self._rate_resume.set()
        self._set_queue_status("状态：停止中…")
        self.log_sig.emit("正在停止队列…（当前视频处理完即停）", "warn")

    def _on_queue_done(self, text):
        self._set_queue_status(text)
        if self.queue_win is not None:
            self.btn_pause_queue.setEnabled(False)
            self.btn_pause_queue.setText("⏸ 暂停")
            self.btn_stop_queue.setEnabled(False)
            self.btn_start_queue.setEnabled(True)
            self.queue_progress.setValue(0)

    def _on_task_done(self, iid):
        self.remove_task(iid, force=True)
        self.queue_done += 1
        if self.queue_win is not None and self.queue_total:
            self.queue_progress.setValue(int(self.queue_done / self.queue_total * 100))

    def _check_queue_schedule(self):
        if self.queue_win is None:
            return
        if self._in_rate_wait:
            return
        if not self.queue_schedule_enable.isChecked():
            self._schedule_fired = False
            return
        if self.queue_running:
            return
        txt = self.queue_schedule_time.text().strip()
        if not txt:
            return
        try:
            hh, mm = txt.split(":")
            hh, mm = int(hh), int(mm)
        except ValueError:
            return
        now = time.localtime()
        if now.tm_hour == hh and now.tm_min == mm:
            if not self._schedule_fired:
                self._schedule_fired = True
                self.log_sig.emit(f"⏰ 定时开始队列（{txt}）", "step")
                self.do_start_queue()
            return
        self._schedule_fired = False

    # ================= 工具 =================

    def _new_iid(self, prefix="i"):
        self._iid_seq += 1
        return f"{prefix}{self._iid_seq}"

    def _is_rate_limited(self, e):
        msg = f"{type(e).__name__}: {e}"
        if any(w in msg for w in RATE_LIMIT_WORDS):
            return True
        if any(c in msg for c in RATE_LIMIT_CODES):
            return True
        return False


if __name__ == "__main__":
    main_entry()
