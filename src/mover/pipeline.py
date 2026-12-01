# -*- coding: utf-8 -*-
"""单条搬运流水线与频道检查。"""
import json
import os
import time
import traceback
from datetime import date, timedelta

from . import bili, config as cfgmod, records, translate, youtube


def _resolve_name(cfg, info, name_override):
    if name_override and name_override.strip():
        return name_override.strip()
    ch = cfgmod.find_channel(cfg, info)
    if ch:
        return ch.get("name", "")
    return info.get("channel") or info.get("uploader") or "未知作者"


def prepare(url, cfg, name_override=None, log=None):
    """抓取 + 翻译 + 作者识别。返回 item dict（供确认/编辑）。"""
    info = youtube.fetch_info(url, cfg.get("proxy", ""), cfg.get("yt_cookies_file", ""),
                              cfg.get("yt_cookies_from_browser", ""))
    vid = info.get("id")
    title_orig = info.get("title") or ""
    desc_orig = info.get("description") or ""
    channel = info.get("channel") or info.get("uploader") or ""
    tcfg = cfg.get("translate", {})
    try:
        title_cn = translate.translate(title_orig, tcfg, "标题")
    except Exception as e:  # noqa: BLE001
        title_cn = title_orig
        if log:
            log(f"标题翻译失败，保留原文: {e}")
    desc_cn = desc_orig
    if cfg.get("desc_mode") in ("both", "translate"):
        try:
            desc_cn = translate.translate_description(desc_orig, tcfg)
            if cfg.get("desc_mode") == "both":
                if desc_cn.strip() != desc_orig.strip():
                    desc_cn = desc_cn + "\n\n—— 原简介 ——\n" + desc_orig
        except Exception as e:  # noqa: BLE001
            desc_cn = desc_orig
            if log:
                log(f"简介翻译失败，保留原文: {e}")
    return {
        "yt_id": vid,
        "url": info.get("webpage_url") or url,
        "title_orig": title_orig,
        "title_cn": title_cn,
        "name": _resolve_name(cfg, info, name_override),
        "channel": channel,
        "duration": info.get("duration") or 0,
        "desc_orig": desc_orig,
        "desc_cn": desc_cn,
        "tags": list(cfg.get("tags", [])),
        "thumbnail": info.get("thumbnail"),
    }


def _build_title_desc(cfg, item):
    name = (item.get("name") or "作者").strip()
    title_cn = (item.get("title_cn") or item.get("title_orig") or "").strip()
    full = f"{name} - {title_cn}"
    if len(full) > 80:
        full = full[:79] + "…"
    title = full

    if cfg.get("desc_mode") == "original":
        desc = item.get("desc_orig") or ""
    else:
        desc = item.get("desc_cn") or item.get("desc_orig") or ""
    note = ""
    if cfg.get("copyright", "reprint") == "reprint":
        note = ("原视频链接：" + item.get("url", "") + chr(10)
                + "原作者：" + item.get("channel", ""))
    return title, _fit_desc(desc, note)


def _fit_desc(desc, note="", limit=1990):
    """按 UTF-8 字节数截断（B 站限制 2000 字节），转载信息完整保留。"""
    note_b = ((chr(10) + chr(10) + note) if note else "").encode("utf-8")
    if len(note_b) > limit - 100:
        note_b = note_b[:limit - 100]
    budget = max(0, limit - len(note_b))
    body_b = (desc or "").strip().encode("utf-8")
    if len(body_b) > budget:
        body_b = body_b[:budget]
    out = body_b.decode("utf-8", "ignore") + note_b.decode("utf-8", "ignore")
    raw = out.encode("utf-8")
    if len(raw) > limit:
        out = raw[:limit].decode("utf-8", "ignore")
    return out.strip()


def _build_tags(cfg, item):
    tags = list(item.get("tags") or cfg.get("tags") or [])
    name = (item.get("name") or "").strip()
    if name and name not in tags:
        tags.append(name)
    tags = [t.strip()[:20] for t in tags if t and t.strip()]
    seen, out = set(), []
    for t in tags:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out[:10] or ["搬运"]


def download_only(item, cfg, log=None, progress=None):
    """只下载视频+封面；本地已有同 id 文件时直接复用（重试不重复下载）。"""
    def _log(msg):
        if log:
            log(msg)

    vid = item.get("yt_id") or ""
    reuse = _reuse_local(vid)
    if reuse:
        _log(f"发现已下载的文件，直接复用：{os.path.basename(reuse[0])}")
        return reuse

    _log(f"开始下载 {item.get('title_orig', '')[:50]}")
    if progress:
        progress("下载", 0, "")
    video_path, cover_path = youtube.download(
        item["url"], cfg.get("quality", "hd"), cfg.get("proxy", ""),
        cfg.get("yt_cookies_file", ""), progress_cb=progress,
        cookies_from_browser=cfg.get("yt_cookies_from_browser", ""))
    _log(f"下载完成: {os.path.basename(video_path)} ({_size(video_path)})")
    return video_path, cover_path


def _reuse_local(vid):
    """查找 data/videos 下已下载的同 id 视频与封面。"""
    if not vid:
        return None
    d = cfgmod.DOWNLOAD_DIR
    video = cover = None
    for ext in ("mp4", "mkv", "webm", "flv", "mov", "ts"):
        p = os.path.join(d, f"{vid}.{ext}")
        if os.path.exists(p) and os.path.getsize(p) > 1024:
            video = p
            break
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = os.path.join(d, f"{vid}.{ext}")
        if os.path.exists(p) and os.path.getsize(p) > 0:
            cover = p
            break
    if video and cover:
        return video, cover
    return None


def upload_only(item, cfg, cred, video_path, cover_path, log=None, progress=None):
    """用已下载的文件上传 → 合集 → 记录。返回记录 dict。"""
    def _log(msg):
        if log:
            log(msg)

    vid = item["yt_id"]
    title, desc = _build_title_desc(cfg, item)
    tags = _build_tags(cfg, item)
    meta = bili.build_meta(cfg, title, desc, tags, source=item.get("url"))
    _log(f"开始上传: {title}")
    if progress:
        progress("上传", 0, "")
    result = bili.upload(video_path, meta, cover_path, cred, log_cb=_log)
    aid, bvid = result.get("aid"), result.get("bvid")
    _log(f"上传成功: {bvid} https://www.bilibili.com/video/{bvid}")

    col_name = (item.get("collection") or cfg.get("collection") or "").strip()
    if col_name:
        try:
            create = item.get("collection_create")
            if create is None:
                create = cfg.get("collection_create")
            sid, sec_id = bili.ensure_collection(
                cred, col_name, cover_path=cover_path,
                create=bool(create))
            cid = bili.get_cid(cred, aid)
            bili.add_to_collection(cred, sid, sec_id, aid, cid, title)
            _log(f"已添加到合集「{col_name}」")
        except Exception as e:  # noqa: BLE001
            _log(f"添加到合集失败（不影响投稿）: {e}")

    if not cfg.get("keep_files"):
        for p in (video_path, cover_path):
            try:
                os.remove(p)
            except OSError:
                pass
        _log("本地视频文件已清理")

    rec = {
        "url": item["url"],
        "name": item.get("name", ""), "title": title,
        "title_orig": item.get("title_orig", ""),
        "bv": bvid, "aid": aid, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    records.mark(vid, "uploaded", **rec)
    return rec


def execute(item, cfg, cred, log=None, progress=None):
    """下载 → 上传 → 合集 → 记录（一步到位）。返回记录 dict。"""
    vid = item["yt_id"]
    try:
        video_path, cover_path = download_only(item, cfg, log=log, progress=progress)
        return upload_only(item, cfg, cred, video_path, cover_path,
                           log=log, progress=progress)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        records.mark(vid, "failed", url=item.get("url"),
                     error=str(e)[:300],
                     time=time.strftime("%Y-%m-%d %H:%M:%S"))
        raise


def _size(path):
    try:
        return f"{os.path.getsize(path) / 1024 / 1024:.1f}MB"
    except OSError:
        return "?"


def _load_dates():
    try:
        with open(os.path.join(cfgmod.DATA_DIR, "chv_dates.json"), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def _save_dates(cache):
    try:
        os.makedirs(cfgmod.DATA_DIR, exist_ok=True)
        with open(os.path.join(cfgmod.DATA_DIR, "chv_dates.json"), "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass


def _parse_day(text):
    try:
        return date(int(text[:4]), int(text[4:6]), int(text[6:8]))
    except Exception:  # noqa: BLE001
        return None


def _handled(vid, uploaded):
    """与按频道页一致的已搬运判定：本地记录 / B 站投稿 / 旧版 mark bug 误记。"""
    rec = records.get(vid) or {}
    if rec.get("status") in ("uploaded", "skipped"):
        return True
    if rec.get("status") == "failed" and "mark() got multiple values" in (rec.get("error") or ""):
        return True
    return vid in uploaded


def check_channels(cfg, log=None, auto_upload=False, cred=None, days=7):
    """检查所有启用频道的最近 days 天新视频（排除已搬运）。"""
    def _log(msg):
        if log:
            log(msg)

    uploaded = bili.list_uploaded_yt_ids(cred) if cred else set()
    if cred:
        _log(f"B 站已投稿识别：{len(uploaded)} 个视频按「已搬运」处理")
    cache = _load_dates()
    cutoff = date.today() - timedelta(days=days)
    new_items = []
    for ch in cfg.get("channels", []):
        if not ch.get("enabled", True):
            continue
        name, url = ch.get("name", ""), ch.get("url", "")
        if not url:
            continue
        try:
            _log(f"检查频道: {name}（只看最近 {days} 天）")
            vids = youtube.channel_videos(
                url, cfg.get("proxy", ""), cfg.get("yt_cookies_file", ""),
                max_n=0,
                cookies_from_browser=cfg.get("yt_cookies_from_browser", ""))
            fresh, checked, stop, i, batch = [], 0, False, 0, 30
            no_date = 0
            while i < len(vids) and not stop:
                chunk = vids[i:i + batch]
                missing = [(v["id"], v.get("url") or
                            f"https://www.youtube.com/watch?v={v['id']}")
                           for v in chunk if not cache.get(v["id"])]
                if missing:
                    got = youtube.video_upload_dates(
                        [u for _, u in missing], cfg.get("proxy", ""),
                        cfg.get("yt_cookies_file", ""),
                        cookies_from_browser=cfg.get("yt_cookies_from_browser", ""),
                        workers=4,
                        progress_cb=lambda d, t: _log(f"发布时间 {d}/{t}"))
                    id_by_url = {u: vid for vid, u in missing}
                    for u, day in got.items():
                        if day:
                            cache[id_by_url[u]] = day
                for v in chunk:
                    checked += 1
                    day = _parse_day(cache.get(v["id"]) or "")
                    if day is None:
                        no_date += 1
                        continue
                    if day < cutoff:
                        stop = True
                        break
                    if not _handled(v["id"], uploaded):
                        fresh.append(v)
                i += batch
            _save_dates(cache)
            msg = f"{name}: 共 {len(vids)} 条，检查 {checked} 条，最近 {days} 天新视频 {len(fresh)} 条"
            if no_date:
                msg += f"（{no_date} 条缺发布时间已跳过）"
            _log(msg)
            for v in fresh:
                v["channel_name"] = name
            new_items.extend(fresh)
        except Exception as e:  # noqa: BLE001
            _log(f"频道 {name} 检查失败: {e}")
    return new_items


def auto_move_new(cfg, cred, new_items, log=None, progress=None):
    """自动搬运新视频（受 max_new_per_channel 限制）。返回成功数。"""
    per_ch = max(1, int(cfg.get("max_new_per_channel", 5)))
    cnt = {}
    ok = 0
    for v in new_items:
        ch = v.get("channel_name", "")
        if cnt.get(ch, 0) >= per_ch:
            continue
        try:
            item = prepare(v["url"], cfg, name_override=ch, log=log)
            rec = execute(item, cfg, cred, log=log, progress=progress)
            cnt[ch] = cnt.get(ch, 0) + 1
            ok += 1
            _ = rec
        except Exception as e:  # noqa: BLE001
            if log:
                log(f"搬运失败 {v.get('title', '')[:40]}: {e}")
    return ok
