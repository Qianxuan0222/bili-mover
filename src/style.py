# -*- coding: utf-8 -*-
"""统一视觉样式：颜色 token + QSS 全局样式表。

设计原则：
- 8px 间距栅格，卡片圆角 12px，控件圆角 8px
- 主色沿用 B 站粉 #fb7299，浅灰底 + 白卡片，用一个强调色而不是满屏彩色
- 层级只用字号/字重/灰度区分，不靠边框堆叠
"""

ACCENT = "#fb7299"
ACCENT_HOVER = "#f25d8e"
ACCENT_PRESSED = "#e8507f"
ACCENT_SOFT = "#ffe9f0"

BG = "#f5f6fa"
CARD = "#ffffff"
TEXT = "#1f2329"
MUTED = "#8a919f"
BORDER = "#e8eaf0"
BORDER_STRONG = "#d9dce4"

OK = "#2fa84f"
WARN = "#e6a23c"
ERR = "#e5534b"
INFO = "#3b82f6"

QSS = f"""
* {{
    outline: 0;
}}
QWidget {{
    background: transparent;
    color: {TEXT};
    font-family: "Microsoft YaHei UI", "PingFang SC", "Segoe UI", sans-serif;
    font-size: 13px;
}}
QMainWindow, QDialog {{
    background: {BG};
}}
QToolTip {{
    background: #2b2f36;
    color: #ffffff;
    border: none;
    padding: 5px 8px;
    border-radius: 6px;
}}

/* ---------- 卡片 / 分区 ---------- */
QFrame#card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
QFrame#softCard {{
    background: #fbfbfd;
    border: 1px solid {BORDER};
    border-radius: 10px;
}}
QFrame#hLine {{
    background: {BORDER};
    max-height: 1px;
    min-height: 1px;
    border: none;
}}

/* ---------- 文字 ---------- */
QLabel#title {{
    font-size: 19px;
    font-weight: 700;
    letter-spacing: 0.2px;
}}
QLabel#subtitle {{
    color: {MUTED};
    font-size: 12px;
}}
QLabel#pageTitle {{
    font-size: 15px;
    font-weight: 600;
}}
QLabel#sectionTitle {{
    font-size: 13px;
    font-weight: 600;
    color: #4b5160;
}}
QLabel#muted {{
    color: {MUTED};
}}
QLabel#hint {{
    color: {MUTED};
    font-size: 12px;
}}
QLabel#logo {{
    background: {ACCENT};
    color: white;
    font-size: 18px;
    font-weight: 800;
    border-radius: 10px;
}}
QLabel#statValue {{
    font-size: 20px;
    font-weight: 700;
}}
QLabel#statusPill {{
    border-radius: 11px;
    padding: 3px 12px;
    font-size: 12px;
    font-weight: 600;
}}
QLabel#statusPill[tone="ok"] {{ background: #e9f7ee; color: #1d7f3d; }}
QLabel#statusPill[tone="warn"] {{ background: #fdf3e3; color: #a86b12; }}
QLabel#statusPill[tone="err"] {{ background: #fdeceb; color: #b8382f; }}
QLabel#statusPill[tone="idle"] {{ background: #f1f2f6; color: {MUTED}; }}
QLabel#statusPill[tone="busy"] {{ background: {ACCENT_SOFT}; color: {ACCENT_PRESSED}; }}

/* ---------- 按钮 ---------- */
QPushButton {{
    background: {CARD};
    border: 1px solid {BORDER_STRONG};
    border-radius: 8px;
    padding: 6px 14px;
    min-height: 20px;
    color: {TEXT};
}}
QPushButton:hover {{
    border-color: {ACCENT};
    color: {ACCENT_PRESSED};
}}
QPushButton:pressed {{
    background: #f6f7fb;
}}
QPushButton:disabled {{
    color: #b8bdc7;
    background: #f4f5f8;
    border-color: {BORDER};
}}
QPushButton#primary {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
    color: #ffffff;
    font-weight: 600;
    padding: 6px 18px;
}}
QPushButton#primary:hover {{
    background: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
    color: #ffffff;
}}
QPushButton#primary:pressed {{
    background: {ACCENT_PRESSED};
}}
QPushButton#primary:disabled {{
    background: #f8c6d6;
    border-color: #f8c6d6;
    color: #ffffff;
}}
QPushButton#danger {{
    color: {ERR};
    border-color: #f3cfcc;
    background: #fffafa;
}}
QPushButton#danger:hover {{
    background: {ERR};
    border-color: {ERR};
    color: #ffffff;
}}
QPushButton#ghost {{
    background: transparent;
    border: 1px solid transparent;
    color: {MUTED};
    padding: 4px 8px;
}}
QPushButton#ghost:hover {{
    background: #f1f2f6;
    color: {TEXT};
}}
QPushButton#chip {{
    border-radius: 14px;
    padding: 4px 14px;
    background: #ffffff;
    border: 1px solid {BORDER_STRONG};
}}
QPushButton#chip:hover {{
    border-color: {ACCENT};
    color: {ACCENT_PRESSED};
}}

/* ---------- 输入 ---------- */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
    background: {CARD};
    border: 1px solid {BORDER_STRONG};
    border-radius: 8px;
    padding: 5px 10px;
    selection-background-color: {ACCENT};
    selection-color: #ffffff;
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
    border-color: {ACCENT};
}}
QLineEdit:disabled, QComboBox:disabled {{
    background: #f6f7fa;
    color: {MUTED};
}}
QLineEdit#taskTitle {{
    font-size: 14px;
    font-weight: 600;
    border: 1px solid transparent;
    background: transparent;
    padding: 2px 4px;
}}
QLineEdit#taskTitle:focus {{
    border: 1px solid {BORDER_STRONG};
    background: {CARD};
}}
QLineEdit#taskSub {{
    border: 1px solid transparent;
    background: transparent;
    color: {MUTED};
    padding: 2px 4px;
}}
QLineEdit#taskSub:focus {{
    border: 1px solid {BORDER_STRONG};
    background: {CARD};
    color: {TEXT};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {ACCENT_PRESSED};
    outline: 0;
}}

/* ---------- 标签页 ---------- */
QTabWidget::pane {{
    border: none;
    background: transparent;
    top: -1px;
}}
QTabBar {{
    qproperty-drawBase: 0;
}}
QTabBar::tab {{
    background: transparent;
    border: none;
    border-bottom: 3px solid transparent;
    padding: 9px 18px;
    margin-right: 2px;
    color: #5b6270;
    font-size: 13px;
}}
QTabBar::tab:hover {{
    color: {TEXT};
    background: #eef0f6;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}}
QTabBar::tab:selected {{
    color: {ACCENT_PRESSED};
    border-bottom: 3px solid {ACCENT};
    font-weight: 600;
}}

/* ---------- 表格 ---------- */
QTableWidget, QTreeWidget {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 10px;
    gridline-color: transparent;
    alternate-background-color: #fbfcfe;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT};
}}
QTableWidget::item, QTreeWidget::item {{
    padding: 4px 6px;
    border: none;
}}
QHeaderView::section {{
    background: #f7f8fb;
    color: {MUTED};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 8px 6px;
    font-size: 12px;
    font-weight: 600;
}}
QTableCornerButton::section {{
    background: #f7f8fb;
    border: none;
}}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #d6d9e2;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: #c2c6d1;
}}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
    height: 0;
    width: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: #d6d9e2;
    border-radius: 5px;
    min-width: 30px;
}}

/* ---------- 进度 / 复选 ---------- */
QProgressBar {{
    background: #eef0f5;
    border: none;
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {ACCENT};
    border-radius: 4px;
}}
QProgressBar#taskProgress {{
    background: #f0f1f5;
    border-radius: 3px;
    height: 6px;
}}
QCheckBox {{
    spacing: 7px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {BORDER_STRONG};
    border-radius: 4px;
    background: {CARD};
}}
QCheckBox::indicator:hover {{
    border-color: {ACCENT};
}}
QCheckBox::indicator:checked {{
    background: {ACCENT};
    border-color: {ACCENT};
    image: none;
}}

/* ---------- 队列卡片 ---------- */
QFrame#taskCard {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
QFrame#taskCard:hover {{
    border-color: #f3c3d2;
}}
QFrame#taskCard[state="running"] {{
    border: 1px solid {ACCENT};
    background: #fffafc;
}}
QFrame#taskCard[state="ok"] {{
    border: 1px solid #cfe9d8;
}}
QFrame#taskCard[state="err"] {{
    border: 1px solid #f3cfcc;
}}
QFrame#taskCard[state="warn"] {{
    border: 1px solid #f5dcb3;
}}
QLabel#taskCover {{
    background: #f2f3f7;
    border: 1px solid {BORDER};
    border-radius: 8px;
    color: {MUTED};
    font-size: 11px;
}}

/* ---------- 日志面板 ---------- */
QTextEdit#logView {{
    background: #fbfcfe;
    border: 1px solid {BORDER};
    border-radius: 10px;
    padding: 8px;
    font-family: "Cascadia Mono", "Consolas", "Microsoft YaHei UI", monospace;
    font-size: 12px;
    color: #33383f;
}}

/* ---------- 状态栏 ---------- */
QStatusBar {{
    background: {BG};
    border-top: 1px solid {BORDER};
    color: {MUTED};
}}
QStatusBar::item {{
    border: none;
}}

/* ---------- 分隔器 ---------- */
QSplitter::handle {{
    background: transparent;
    height: 6px;
}}
QSplitter::handle:hover {{
    background: {BORDER};
}}
"""
