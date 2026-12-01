# -*- coding: utf-8 -*-
"""B 站侧：扫码登录、上传、合集、可见性设置。

登录态仅保存在本机 data/login.json，代码只与 bilibili.com 通信。
"""
import asyncio
import io
import re
import time

import requests
from bilibili_api import Credential, login_v2, user, video, video_uploader
from bilibili_api.utils.picture import Picture

from . import config as cfgmod

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Referer": "https://member.bilibili.com/"}


# ---------- 登录 ----------

def save_credential(cred: Credential):
    cfgmod.save_login({
        "SESSDATA": cred.sessdata or "",
        "bili_jct": cred.bili_jct or "",
        "buvid3": cred.buvid3 or "",
        "buvid4": cred.buvid4 or "",
        "DedeUserID": cred.dedeuserid or "",
        "ac_time_value": cred.ac_time_value or "",
    })


def load_credential():
    saved = cfgmod.get_login()
    if not saved:
        return None

    def pick(*keys):
        for k in keys:
            v = saved.get(k)
            if v:
                return v
        return None

    sessdata = pick("SESSDATA", "sessdata")
    if not sessdata:
        return None
    return Credential(
        sessdata=sessdata,
        bili_jct=pick("bili_jct", "BILI_JCT"),
        buvid3=pick("buvid3", "BUVID3"),
        buvid4=pick("buvid4", "BUVID4"),
        dedeuserid=pick("DedeUserID", "dedeuserid", "DEDEUSERID"),
        ac_time_value=pick("ac_time_value", "AC_TIME_VALUE"),
    )


def login_with_qr(qr_img_cb=None, state_cb=None):
    """扫码登录（阻塞，放到子线程调用）。成功返回 Credential。

    直接用 requests 走 B 站官方扫码登录接口（bilibili-api 的 check_state 在
    当前 B 站接口下解析不到 SESSDATA，所以这里自己实现）。
    """
    import io as _io

    import qrcode

    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://www.bilibili.com/"})

    try:
        session.get("https://www.bilibili.com/", timeout=15)
    except Exception:  # noqa: BLE001
        pass

    # 1) 申请二维码
    r = session.get(
        "https://passport.bilibili.com/x/passport-login/web/qrcode/generate",
        timeout=15)
    data = r.json()["data"]
    qr_link = data["url"]
    qr_key = data["qrcode_key"]

    # 2) 推二维码图片
    if qr_img_cb:
        try:
            qr = qrcode.QRCode()
            qr.add_data(qr_link)
            img = qr.make_image()
            buf = _io.BytesIO()
            img.save(buf, format="PNG")
            qr_img_cb(buf.getvalue())
        except Exception:  # noqa: BLE001
            pass

    # 3) 轮询扫码状态
    last_state = None
    resp_data = {}
    state = "WAIT"
    while True:
        rr = session.get(
            "https://passport.bilibili.com/x/passport-login/web/qrcode/poll",
            params={"qrcode_key": qr_key}, timeout=15)
        try:
            body = rr.json()
        except Exception:  # noqa: BLE001
            body = {}
        resp_data = body.get("data") or {}
        code = resp_data.get("code", 0)
        if code == 86101:
            state = "WAIT"
        elif code == 86090:
            state = "SCAN"
        elif code == 86038:
            state = "TIMEOUT"
        else:
            state = "DONE"
        if state != last_state:
            last_state = state
            if state_cb:
                state_cb(state)
        if state in ("DONE", "TIMEOUT"):
            break
        time.sleep(1.2)

    if state == "TIMEOUT":
        raise RuntimeError("二维码已过期，请重新扫码")

    # 4) 从回调 URL 里解析 cookies
    cookies = {}
    cred_url = resp_data.get("url") or ""
    if "?" in cred_url:
        for part in cred_url.split("?")[1].split("&"):
            if "=" not in part: continue
            k, v = part.split("=", 1)
            cookies[k] = v
    for c in session.cookies:
        cookies.setdefault(c.name, c.value)
    sessdata = cookies.get("SESSDATA") or cookies.get("sessdata") or ""
    if not sessdata:
        raise RuntimeError("登录成功但没拿到 SESSDATA（B 站接口返回异常）")

    cred = Credential(
        sessdata=sessdata,
        bili_jct=cookies.get("bili_jct") or "",
        buvid3=cookies.get("buvid3") or "",
        buvid4=cookies.get("buvid4") or "",
        dedeuserid=cookies.get("DedeUserID") or cookies.get("dedeuserid") or "",
        ac_time_value=resp_data.get("refresh_token") or "",
    )
    save_credential(cred)
    return cred


def check_login(cred: Credential):
    """校验登录态，返回 (ok, 昵称或错误信息)。"""
    if cred is None:
        return False, "未登录"
    try:
        info = asyncio.run(user.get_self_info(cred))
        name = (info or {}).get("name", "")
        return True, name
    except Exception as e:  # noqa: BLE001
        return False, f"登录态失效: {e}"


def list_uploaded_yt_ids(cred, limit=None):
    """拉 B 站账号已发布视频（默认翻完所有页），从简介提取已搬运的 YouTube 视频 id 集合。"""
    ids = set()
    if cred is None or not cred.dedeuserid:
        return ids
    try:
        u = user.User(int(cred.dedeuserid), credential=cred)

        async def _walk_all():
            out = []
            pn = 1
            max_pages = 40 if not limit else max(1, (int(limit) + 49) // 50)
            while pn <= max_pages:
                data = await u.get_videos(ps=50, pn=pn)
                vlist = (data.get("list") or {}).get("vlist") or []
                if not vlist:
                    break
                out.extend(vlist)
                if len(vlist) < 50:
                    break
                pn += 1
            return out

        for v in asyncio.run(_walk_all()):
            desc = v.get("description") or ""
            ids.update(re.findall(r"youtube\.com/watch\?v=([A-Za-z0-9_-]{11})", desc))
            ids.update(re.findall(r"youtu\.be/([A-Za-z0-9_-]{11})", desc))
        for v in asyncio.run(user.User(int(cred.dedeuserid), credential=cred).get_videos(ps=1)):
            pass
    except Exception:  # noqa: BLE001
        pass
    return ids


# ---------- 上传 ----------

def build_meta(cfg, title, desc, tags, tid=None, source=None):
    """构造投稿 meta dict（含隐私字段）。"""
    tid = tid or cfg.get("tid", 136)
    original = cfg.get("copyright", "reprint") == "original"
    vm = video_uploader.VideoMeta(
        tid=tid,
        title=title,
        desc=desc,
        cover=Picture(),
        tags=tags,
        original=original,
        source=source if source else None,
        no_reprint=bool(cfg.get("no_reprint")),
        up_close_danmu=bool(cfg.get("up_close_danmu")),
        up_close_reply=bool(cfg.get("up_close_reply")),
    )
    meta = vm.__dict__()
    meta["is_only_self"] = 1 if cfg.get("only_self") else 0
    meta["no_disturbance"] = 0 if cfg.get("no_disturbance") else 1
    delay = cfg.get("delay_hours") or 0
    if delay > 0:
        meta["dtime"] = int(time.time()) + int(delay * 3600)
    return meta


def upload(file_path, meta, cover_path, cred: Credential, log_cb=None):
    """上传单 P 视频。返回 {aid, bvid}。"""
    def _log(msg):
        if log_cb:
            log_cb(msg)

    pages = [video_uploader.VideoUploaderPage(
        path=file_path, title=meta.get("title", ""), description=meta.get("desc", ""))]
    up = video_uploader.VideoUploader(
        pages=pages, meta=meta, credential=cred, cover=cover_path)

    ev = video_uploader.VideoUploaderEvents
    up.add_event_listener(ev.PREUPLOAD.value, lambda d: _log("获取上传参数…"))
    up.add_event_listener(ev.PRE_CHUNK.value, lambda d: _log("开始上传视频…"))
    up.add_event_listener(ev.PRE_PAGE_SUBMIT.value, lambda d: _log("上传完成，提交稿件…"))
    up.add_event_listener(ev.PRE_COVER.value, lambda d: _log("上传封面…"))
    up.add_event_listener(ev.PRE_SUBMIT.value, lambda d: _log("提交投稿信息…"))
    up.add_event_listener(ev.FAILED.value, lambda d: _log(f"上传失败: {d}"))

    result = asyncio.run(up.start())
    if not result or not result.get("bvid"):
        raise RuntimeError(f"上传返回异常: {result}")
    return result


def get_cid(cred: Credential, aid: int):
    """取稿件第一 P 的 cid（合集添加需要）。用创作中心接口，能查审核中的稿件。"""
    try:
        data = _get(cred, "https://member.bilibili.com/x/vupre/web/archive/view",
                    params={"aid": aid})
        videos = data.get("videos") or []
        if videos:
            return int(videos[0].get("cid"))
    except Exception:  # noqa: BLE001
        pass
    # 退回旧接口（已发布稿件）
    info = asyncio.run(video.Video(aid=aid, credential=cred).get_info())
    return info.get("cid") or (info.get("pages") or [{}])[0].get("cid")


# ---------- 合集 ----------

def _get(cred, url, params=None):
    r = requests.get(url, params=params, headers=HEADERS,
                     cookies=cred.get_cookies(), timeout=30)
    data = r.json()
    if data.get("code") != 0:
        raise RuntimeError(f"B站接口错误 {data.get('code')}: {data.get('message')} ({url})")
    return data.get("data", {})


def _post(cred, url, json_body=None, form=None):
    params = {"csrf": cred.bili_jct}
    r = requests.post(url, params=params, json=json_body, data=form,
                      headers=HEADERS, cookies=cred.get_cookies(), timeout=30)
    data = r.json()
    if data.get("code") != 0:
        raise RuntimeError(f"B站接口错误 {data.get('code')}: {data.get('message')} ({url})")
    return data.get("data", {})


def list_collections(cred):
    """返回 [{id, title, section_id}]。"""
    out = []
    page = 1
    while True:
        data = _get(cred, "https://member.bilibili.com/x2/creative/web/seasons",
                    params={"pn": page, "ps": 30})
        items = data.get("seasons") or []
        for it in items:
            s = it.get("season") or {}
            if s.get("id") and s.get("title"):
                secs = (it.get("sections") or {}).get("sections") or []
                out.append({
                    "id": s["id"],
                    "title": s["title"],
                    "section_id": secs[0].get("id") if secs else None,
                })
        if len(items) < 30:
            break
        page += 1
    return out


def create_collection(cred, title, cover_path):
    """创建合集（带审核）。返回合集 id。"""
    if cover_path:
        pic = Picture().from_file(cover_path)
        cover_url = asyncio.run(video_uploader.upload_cover(pic, cred))
    else:
        cover_url = ""
    data = _post(cred, "https://member.bilibili.com/x2/creative/web/season/add",
                 form={"title": title, "desc": "", "cover": cover_url,
                       "season_price": 0})
    return int(data)


def get_collection_section(cred, season_id):
    """取合集默认小节 id。"""
    data = _get(cred, "https://member.bilibili.com/x2/creative/web/season/section",
                params={"id": season_id})
    sec = data.get("section") or {}
    sid = sec.get("id")
    if sid:
        return int(sid)
    # 兼容：seasons 列表里带 sections
    for item in list_collections(cred):
        if item["id"] == season_id:
            secs = (item.get("sections") or {}).get("sections") or []
            if secs:
                return int(secs[0]["id"])
    raise RuntimeError(f"未找到合集 {season_id} 的小节")


def add_to_collection(cred, season_id, section_id, aid, cid, title):
    _post(cred, "https://member.bilibili.com/x2/creative/web/season/section/episodes/add",
          json_body={
              "sectionId": section_id,
              "episodes": [{"aid": int(aid), "cid": int(cid),
                            "title": title, "charging_pay": 0}],
          })


def ensure_collection(cred, name, cover_path=None, create=False):
    """按名字找合集，找不到且 create=True 则自动创建。返回 (season_id, section_id)。"""
    for c in list_collections(cred):
        if c["title"] == name:
            return c["id"], c.get("section_id")
    if not create:
        raise RuntimeError(f"未找到合集「{name}」（可在设置中开启自动创建）")
    sid = create_collection(cred, name, cover_path)

    for c in list_collections(cred):
        if c["id"] == sid:
            return sid, c.get("section_id")
    return sid, None
