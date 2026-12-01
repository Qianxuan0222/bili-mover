# -*- coding: utf-8 -*-
"""配置读写。config.json 位于项目根目录，全部本地存储。"""
import json
import os
import sys


def _root_dir():
    # 打包（PyInstaller）后以 exe 所在目录作为根目录
    # 源码运行时以本包的上级目录（项目根目录）作为根目录
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


ROOT = _root_dir()
CONFIG_PATH = os.path.join(ROOT, "config.json")
LOGIN_PATH = os.path.join(ROOT, "data", "login.json")
RECORDS_PATH = os.path.join(ROOT, "data", "records.json")
DATA_DIR = os.path.join(ROOT, "data")
DOWNLOAD_DIR = os.path.join(ROOT, "data", "videos")

DEFAULTS = {
    "proxy": "",                    # 代理，如 http://127.0.0.1:7890
    "quality": "hd",                # hd=1080p mp4 优先；best=最高画质
    "tid": 136,                     # 分区：136=游戏-音游
    "tags": ["音游"],               # 默认标签
    "desc_mode": "both",            # both=译文+原文 / original=仅原文 / translate=仅译文
    "copyright": "reprint",         # reprint=转载 / original=自制
    "no_reprint": False,            # 禁止转载
    "up_close_danmu": False,        # 关闭弹幕
    "up_close_reply": False,        # 关闭评论
    "only_self": False,             # 仅自己可见（空间隐藏）
    "no_disturbance": False,        # 不推送到动态
    "delay_hours": 0,               # 定时发布（小时后），0=立即
    "collection": "",               # 要添加到的合集名
    "collection_create": False,     # 合集不存在时自动创建
    "keep_files": False,            # 上传成功后是否保留本地视频文件
    "translate": {
        "engine": "auto",           # auto / google / mymemory / llm
        "llm_api": "",              # OpenAI 兼容 API 地址，如 https://api.deepseek.com/v1
        "llm_key": "",
        "llm_model": "deepseek-chat",
        "llm_reasoning_effort": "", # 思考强度：空=默认 / low / medium / high
    },
    "yt_cookies_file": "",          # 可选：YouTube cookies.txt（应对需要登录的视频）
    **{"yt_cookies_from_browser": "",   # 或直接读浏览器 cookies：edge / chrome / firefox…
       "check_interval_hours": 6,   # GUI 自动检查间隔（小时），0=关闭
       "max_new_per_channel": 5,    # 每次检查每频道最多处理条数
       "upload_interval": 60,       # 两次上传之间的最小间隔（分钟）
       "channels": []},             # [{"name": "社区名", "url": "频道链接", "enabled": true}]
}


def _load(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def _save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load_config():
    cfg = DEFAULTS.copy()
    saved = _load(CONFIG_PATH, {})
    if isinstance(saved, dict):
        for k, v in saved.items():
            if k == "translate" and isinstance(v, dict):
                cfg["translate"].update(v)
            else:
                cfg[k] = v
    return cfg


def save_config(cfg):
    _save(CONFIG_PATH, cfg)


def find_channel(cfg, info):
    """按视频信息匹配内置作者。info 含 channel_id / channel_url / uploader_id / channel。"""
    if not isinstance(info, dict):
        return None
    cid = info.get("channel_id") or ""
    curl = info.get("channel_url") or ""
    uid = (info.get("uploader_id") or "").lstrip("@")
    disp = info.get("channel") or info.get("uploader") or ""
    for ch in cfg.get("channels", []):
        if not ch.get("enabled", True):
            continue
        url = ch.get("url", "") or ""
        if cid and ("/channel/" + cid in url or cid in url):
            return ch
        if curl and curl in url:
            return ch
        handle = (url.rstrip("/").split("/")[-1] or "").lstrip("@")
        if uid and handle and uid.lower() == handle.lower():
            return ch
        if disp and ch.get("name") and disp == ch.get("name"):
            return ch
    return None


def get_login():
    return _load(LOGIN_PATH, {})


def save_login(obj):
    _save(LOGIN_PATH, obj)
