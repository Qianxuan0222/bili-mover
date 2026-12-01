# -*- coding: utf-8 -*-
"""已搬运记录（本地 JSON），用于检查更新时去重。"""
import json
import os

from . import config as cfgmod


def load():
    try:
        with open(cfgmod.RECORDS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save(records):
    os.makedirs(os.path.dirname(cfgmod.RECORDS_PATH), exist_ok=True)
    with open(cfgmod.RECORDS_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def is_handled(yt_id):
    rec = load().get(yt_id)
    return rec is not None and rec.get("status") in ("uploaded", "skipped")


def mark(yt_id, status, **extra):
    records = load()
    item = records.get(yt_id, {})
    item["status"] = status
    item.update(extra)
    records[yt_id] = item
    save(records)


def get(yt_id):
    return load().get(yt_id)
