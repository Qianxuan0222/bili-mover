# -*- coding: utf-8 -*-
"""可复用控件：任务卡片、表格构造、缩略图加载。"""
import urllib.request

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
    QLabel, QLineEdit, QProgressBar, QPushButton, QSizePolicy, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QAbstractItemView, QHeaderView,
)

from style import ACCENT, ERR, MUTED, OK, WARN, BORDER

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")


# ---------------- 图片 ----------------

def fetch_image(url, proxy="", timeout=20):
    """下载图片字节（走应用内代理设置，失败返回 None）。"""
    if not url:
        return None
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers) if handlers else urllib.request.build_opener()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with opener.open(req, timeout=timeout) as r:
            return r.read()
    except Exception:  # noqa: BLE001
        return None


def pixmap_from_bytes(data, w, h):
    pix = QPixmap()
    if not data or not pix.loadFromData(data):
        return None
    return pix.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)


# ---------------- 表格 ----------------

def make_table(heads, widths, stretch_last=True):
    tree = QTableWidget(0, len(heads))
    tree.setHorizontalHeaderLabels(heads)
    tree.verticalHeader().setVisible(False)
    tree.setSelectionBehavior(QAbstractItemView.SelectRows)
    tree.setSelectionMode(QAbstractItemView.SingleSelection)
    tree.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tree.setAlternatingRowColors(True)
    tree.setShowGrid(False)
    tree.setWordWrap(False)
    tree.verticalHeader().setDefaultSectionSize(40)
    for i, w in enumerate(widths):
        tree.setColumnWidth(i, w)
        tree.horizontalHeader().setSectionResizeMode(i, QHeaderView.Interactive)
    tree.horizontalHeader().setStretchLastSection(stretch_last)
    return tree


def set_cell(tree, r, c, text, check=False, checked=False, data=None):
    it = QTableWidgetItem(text)
    if check:
        it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
        it.setCheckState(Qt.Checked if checked else Qt.Unchecked)
    else:
        # 显式去掉 Qt 默认带的可勾选标记，避免没有复选框的行被全选顺带勾上
        it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
    if data is not None:
        it.setData(Qt.UserRole, data)
    if isinstance(text, str) and text:
        it.setToolTip(text)
    tree.setItem(r, c, it)
    return it


def row_iid(tree, row):
    it = tree.item(row, 0)
    if it is None:
        return None
    return it.data(Qt.UserRole)


def all_rows(tree):
    return list(range(tree.rowCount()))


def checked_rows(tree, visible_only=True):
    out = []
    for r in range(tree.rowCount()):
        if visible_only and tree.isRowHidden(r):
            continue
        it = tree.item(r, 0)
        if it is None:
            continue
        if (it.flags() & Qt.ItemIsUserCheckable) and it.checkState() == Qt.Checked:
            out.append(r)
    return out


def toggle_all_visible(tree, on):
    for r in range(tree.rowCount()):
        if tree.isRowHidden(r):
            continue
        it = tree.item(r, 0)
        if it is None:
            continue
        if not (it.flags() & Qt.ItemIsUserCheckable):
            continue
        it.setCheckState(Qt.Checked if on else Qt.Unchecked)


def make_collection_combo(names, current=""):
    combo = QComboBox()
    combo.addItem("（不添加合集）")
    for n in names:
        combo.addItem(n)
    if current:
        idx = combo.findText(current)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.setEditable(True)
            combo.setCurrentText(current)
    return combo


def collection_text(combo):
    """归一化：空 / 以（开头 → 视为不添加合集。"""
    if not isinstance(combo, QComboBox):
        return ""
    txt = combo.currentText().strip()
    if (not txt) or txt.startswith("（"):
        return ""
    return txt


# ---------------- 任务卡片 ----------------

class TaskCard(QFrame):
    edit_requested = Signal(str)
    remove_requested = Signal(str)

    def __init__(self, iid, item, collections, parent=None):
        super().__init__(parent)
        self.iid = iid
        self.setObjectName("taskCard")
        self.setProperty("state", "idle")

        h = QHBoxLayout(self)
        h.setContentsMargins(14, 12, 14, 12)
        h.setSpacing(14)

        self.check = QCheckBox()
        self.check.setChecked(True)
        self.check.setToolTip("勾选后才会参与「开始队列」")
        h.addWidget(self.check, 0, Qt.AlignTop)

        self.cover = QLabel("加载中…")
        self.cover.setObjectName("taskCover")
        self.cover.setFixedSize(160, 90)
        self.cover.setAlignment(Qt.AlignCenter)
        self.cover.setScaledContents(False)
        h.addWidget(self.cover, 0, Qt.AlignTop)

        mid = QVBoxLayout()
        mid.setSpacing(4)
        self.title = QLineEdit(item.get("title_cn") or item.get("title_orig") or "")
        self.title.setObjectName("taskTitle")
        self.title.setPlaceholderText("中文标题（发布时用）")
        mid.addWidget(self.title)

        self.name = QLineEdit(item.get("name") or "")
        self.name.setObjectName("taskSub")
        self.name.setPlaceholderText("作者显示名")
        mid.addWidget(self.name)

        col_row = QHBoxLayout()
        col_row.setSpacing(6)
        lb = QLabel("合集")
        lb.setObjectName("muted")
        col_row.addWidget(lb)
        self.combo = make_collection_combo(collections, item.get("collection", ""))
        col_row.addWidget(self.combo, 1)
        mid.addLayout(col_row)

        state_row = QHBoxLayout()
        state_row.setSpacing(8)
        self.state_label = QLabel("待开始")
        self.state_label.setObjectName("hint")
        self.state_label.setMinimumWidth(120)
        state_row.addWidget(self.state_label)
        self.progress = QProgressBar()
        self.progress.setObjectName("taskProgress")
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        state_row.addWidget(self.progress, 1)
        mid.addLayout(state_row)
        h.addLayout(mid, 1)

        btns = QVBoxLayout()
        btns.setSpacing(6)
        b_edit = QPushButton("编辑")
        b_edit.setToolTip("编辑标签与简介")
        b_edit.clicked.connect(lambda: self.edit_requested.emit(self.iid))
        btns.addWidget(b_edit)
        b_del = QPushButton("移除")
        b_del.setObjectName("danger")
        b_del.clicked.connect(lambda: self.remove_requested.emit(self.iid))
        btns.addWidget(b_del)
        btns.addStretch(1)
        h.addLayout(btns)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(31, 35, 41, 18))
        self.setGraphicsEffect(shadow)

    # ---- 数据 ----
    def is_checked(self):
        return self.check.isChecked()

    def set_checked(self, on):
        self.check.setChecked(bool(on))

    def values(self):
        return {
            "title_cn": self.title.text().strip(),
            "name": self.name.text().strip(),
            "collection": collection_text(self.combo),
        }

    # ---- 展示 ----
    def set_cover(self, data):
        pix = pixmap_from_bytes(data, 160, 90)
        if pix is None:
            self.cover.setText("无封面")
            return
        self.cover.setPixmap(pix)

    def set_state(self, state, text, pct=None):
        colors = {"running": ACCENT, "ok": OK, "err": ERR, "warn": WARN, "idle": MUTED}
        self.state_label.setText(text)
        self.state_label.setStyleSheet(f"color: {colors.get(state, MUTED)};")
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)
        if pct is not None:
            self.progress.setValue(int(max(0, min(100, pct))))

    def set_progress(self, phase, pct, speed=""):
        txt = f"{phase} {pct:.0f}%"
        if speed:
            txt += f" · {speed}"
        self.state_label.setText(txt)
        self.state_label.setStyleSheet(f"color: {ACCENT};")
        self.progress.setValue(int(max(0, min(100, pct))))
