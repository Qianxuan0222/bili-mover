# -*- coding: utf-8 -*-
"""YouTube 抓取与下载（yt-dlp）。"""
import glob
import os

import imageio_ffmpeg
import yt_dlp

from . import config as cfgmod

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def _base_opts(proxy, cookies_file, cookies_from_browser=""):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "ffmpeg_location": FFMPEG,
        "retries": 5,
        "socket_timeout": 30,
        # 新版 yt-dlp 解析 YouTube 需要 JS 运行时（本机装了 Node 就用它）
        "js_runtimes": {"node": {}},
    }
    if proxy:
        opts["proxy"] = proxy
    if cookies_from_browser:
        opts["cookiesfrombrowser"] = (cookies_from_browser,)
    elif cookies_file and os.path.exists(cookies_file):
        opts["cookiefile"] = cookies_file
    has_cookies = bool(cookies_from_browser) or (bool(cookies_file)
                                                and os.path.exists(cookies_file))
    if not has_cookies:
        # 没有登录态时改用 android 客户端，规避 YouTube 的登录/403 校验
        # （有 cookies 时保持默认客户端，画质更全）
        opts["extractor_args"] = {"youtube": {"player_client": ["android", "android_vr"]}}

    return opts


def _format_selector(quality):
    if quality == "best":
        return "bv*+ba/b"
    if quality == "fhd":
        # fhd：优先 1080p 及以上的 mp4
        return ("bv*[ext=mp4][height>=1080]+ba[ext=m4a]"
                "/b[ext=mp4][height>=1080]/bv*[height>=1080]+ba/b")
    # hd：优先 1080p 及以下的 H.264 mp4，否则退回任意最高画质
    return ("bv*[ext=mp4][height<=1080]+ba[ext=m4a]"
            "/b[ext=mp4][height<=1080]/bv*+ba/b")


def fetch_info(url, proxy="", cookies_file="", cookies_from_browser=""):
    """只抓元信息，不下载。返回 info dict。"""
    opts = _base_opts(proxy, cookies_file, cookies_from_browser)
    opts["skip_download"] = True
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)


def download(url, quality="hd", proxy="", cookies_file="",
             download_dir=None, progress_cb=None, cookies_from_browser=""):
    """下载视频+封面。返回 (video_path, cover_path)。"""
    download_dir = download_dir or cfgmod.DOWNLOAD_DIR
    os.makedirs(download_dir, exist_ok=True)
    opts = _base_opts(proxy, cookies_file, cookies_from_browser)
    opts.update({
        "format": _format_selector(quality),
        "outtmpl": os.path.join(download_dir, "%(id)s.%(ext)s"),
        "writethumbnail": True,
        "merge_output_format": "mp4" if quality == "hd" else "mkv",
        "concurrent_fragment_downloads": 4,
    })
    if progress_cb:
        def hook(d):
            if d.get("status") == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                done = d.get("downloaded_bytes") or 0
                pct = (done / total * 100) if total else 0
                progress_cb("下载", pct, d.get("_speed_str", ""))
            elif d.get("status") == "finished":
                progress_cb("下载完成，处理中", 100, "")
        opts["progress_hooks"] = [hook]

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        vid = info.get("id")

    # 找视频文件（可能 mp4/mkv/webm）
    candidates = []
    for ext in ("mp4", "mkv", "webm", "flv", "mov", "ts"):
        candidates += glob.glob(os.path.join(download_dir, f"{vid}.{ext}"))
    video_path = candidates[0] if candidates else None
    if not video_path:
        raise RuntimeError("下载完成但未找到视频文件")

    cover_path = _ensure_cover(info, vid, download_dir)
    return video_path, cover_path


def _ensure_cover(info, vid, download_dir):
    """优先 yt-dlp 下载的封面，其次按 thumbnail URL 下载，统一转 jpg。"""
    from PIL import Image
    for ext in ("jpg", "jpeg", "webp", "png"):
        for f in glob.glob(os.path.join(download_dir, f"{vid}.{ext}")):
            return _to_jpg(f)
    url = info.get("thumbnail")
    if url:
        import urllib.request
        tmp = os.path.join(download_dir, f"{vid}_thumb")
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=30) as r, open(tmp, "wb") as f:
            f.write(r.read())
        return _to_jpg(tmp)
    raise RuntimeError("未获取到视频封面")


def _to_jpg(path):
    from PIL import Image
    jpg = os.path.splitext(path)[0] + ".jpg"
    if path.lower().endswith(".jpg") and path == jpg:
        return path
    try:
        img = Image.open(path).convert("RGB")
        img.save(jpg, "JPEG", quality=95)
        if os.path.abspath(path) != os.path.abspath(jpg):
            try:
                os.remove(path)
            except OSError:
                pass
        return jpg
    except Exception:
        return path if os.path.exists(path) else None


def channel_videos(channel_url, proxy="", cookies_file="", max_n=30,
                   cookies_from_browser=""):
    """列出频道最近视频（扁平列表，不下载）。返回 [{id, title, url, uploader}]。"""
    opts = _base_opts(proxy, cookies_file, cookies_from_browser)
    opts.update({"extract_flat": True, "skip_download": True})
    if max_n and max_n > 0:
        opts["playlistend"] = max_n
    url = channel_url.rstrip("/") + "/videos"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    out = []
    for e in info.get("entries") or []:
        if not e:
            continue
        out.append({
            "id": e.get("id"),
            "title": e.get("title") or "",
            "url": e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}",
            "uploader": (info.get("channel") or info.get("uploader") or ""),
        })
    return out


def video_upload_dates(urls, proxy="", cookies_file="", cookies_from_browser="",
                       workers=4, progress_cb=None):
    """批量取视频发布时间（upload_date）。返回 {url: 'YYYYMMDD'}。"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    out = {}
    if not urls:
        return out

    def one(u):
        opts = _base_opts(proxy, cookies_file, cookies_from_browser)
        opts["skip_download"] = True
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(u, download=False, process=False) or {}
            return u, info.get("upload_date") or ""
        except Exception:  # noqa: BLE001
            return u, ""

    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as ex:
        futs = [ex.submit(one, u) for u in urls]
        done = 0
        for f in as_completed(futs):
            u, day = f.result()
            out[u] = day
            done += 1
            if progress_cb and (done % 20 == 0 or done == len(urls)):
                progress_cb(done, len(urls))
    return out


def export_browser_cookies(browser="edge", out_path=None):
    """从浏览器导出登录态到 Netscape cookies.txt（需先关闭浏览器）。返回路径。"""
    from yt_dlp.cookies import extract_cookies_from_browser
    out_path = out_path or os.path.join(cfgmod.ROOT, "cookies.txt")
    jar = extract_cookies_from_browser(browser)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# Netscape HTTP Cookie File\n")
        for c in jar:
            domain = c.domain or ""
            flag = "TRUE" if domain.startswith(".") else "FALSE"
            secure = "TRUE" if c.secure else "FALSE"
            expires = str(int(c.expires)) if c.expires else "0"
            f.write(f"{domain}\t{flag}\t{c.path}\t{secure}\t{expires}\t{c.name}\t{c.value or ''}\n")
    return out_path
