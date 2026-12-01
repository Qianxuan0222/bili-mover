# -*- coding: utf-8 -*-
"""翻译引擎：标题/简介 英/韩 → 简体中文。

引擎链：auto = llm(如配置) → google(dict-chrome-ex 免费端点) → mymemory(免费, 有字数限制)。
文本只发送给你选择的翻译服务，详见 README 隐私说明。
"""
import json
import re
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

HANGUL = re.compile(r"[\uac00-\ud7af]")
CJK = re.compile(r"[\u4e00-\u9fff]")

LLM_PROMPT = (
    "你是专业的韩文视频搬运翻译。只把韩文部分翻译成简体中文，所有英文内容一律原样保留、不要翻译"
    "（包括音游术语、游戏名、歌曲名、曲名、谱面名、人名、难度名、缩写等）。"
    "要求：1) 韩文翻成符合中文表达习惯的简体中文；2) 英文原样保留；"
    "3) 直接输出结果，不要任何解释。"
    "原文：\n{text}"
)


def detect_lang(text):
    """返回 ko / en / zh。"""
    if not text:
        return "en"
    if HANGUL.search(text):
        return "ko"
    if CJK.search(text):
        return "zh"
    return "en"


def _http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def _http_post(url, data=None, headers=None, timeout=30):
    req = urllib.request.Request(
        url, data=data, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def google_translate(text, src="auto", target="zh-CN"):
    q = urllib.parse.quote(text)
    url = ("https://translate.googleapis.com/translate_a/t"
           f"?client=dict-chrome-ex&sl={src}&tl={target}&q={q}")
    raw = _http_get(url)
    data = json.loads(raw)
    if isinstance(data, list) and data:
        return str(data[0])
    raise ValueError("google translate 响应异常: %s" % raw[:120])


def mymemory_translate(text, src, target="zh-CN"):
    q = urllib.parse.quote(text)
    url = ("https://api.mymemory.translated.net/get"
           f"?q={q}&langpair={src}|{target}")
    data = json.loads(_http_get(url))
    resp = data.get("responseData", {})
    out = resp.get("translatedText", "")
    if out and out != "PLEASE SELECT TWO DISTINCT LANGUAGES":
        return out
    raise ValueError("mymemory 翻译失败: %s" % json.dumps(data)[:120])


def llm_translate(text, cfg, kind="标题"):
    import urllib.request as ur

    payload = {
        "model": cfg.get("llm_model") or "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是专业的翻译助手。"},
            {"role": "user", "content": LLM_PROMPT.format(kind=kind, text=text)},
        ],
        "temperature": 0.3,
        "stream": False,
        "max_tokens": 4000,
    }
    effort = (cfg.get("llm_reasoning_effort") or "").strip()
    if effort:
        payload["reasoning_effort"] = effort
    base = (cfg.get("llm_api") or "").rstrip("/")
    if not base or not cfg.get("llm_key"):
        raise ValueError("未配置 LLM API")
    req = ur.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + cfg["llm_key"]})
    with ur.urlopen(req, timeout=90) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return data["choices"][0]["message"]["content"].strip()


def translate(text, cfg=None, kind="标题"):
    """翻译一段文本。cfg 为 config 中的 translate 字典。返回中文。"""
    cfg = cfg or {}
    if not text or not text.strip():
        return ""
    lang = detect_lang(text)
    if lang in ("zh", "en"):
        # 中文不必翻译；纯英文（无韩文）也原样保留
        return text
    src = "ko"

    engine = cfg.get("engine", "auto")
    errors = []
    tries = []
    if engine in ("auto", "llm", "deepseek") and cfg.get("llm_api") and cfg.get("llm_key"):
        tries.append("llm")
    if engine in ("auto", "google"):
        tries.append("google")
    # mymemory 免费接口可能返回不相关的缓存翻译，只在用户明确选择时使用
    if engine == "mymemory":
        tries.append("mymemory")
    if engine == "llm" and "llm" not in tries:
        tries.append("llm")
    if engine == "deepseek" and "llm" not in tries:
        tries.append("llm")
    if not tries:
        tries.append("google")

    for name in tries:
        try:
            if name == "llm":
                return llm_translate(text, cfg, kind)
            if name == "google":
                return google_translate(text, src)
            if name == "mymemory":
                return mymemory_translate(text, src)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: {e}")
            time.sleep(0.5)
    raise RuntimeError("所有翻译引擎失败: " + " | ".join(errors))


def translate_description(desc, cfg):
    """简介翻译：按段落分批（mymemory 单次 500 字限制），失败段落保留原文。"""
    lang = detect_lang(desc)
    if lang in ("zh", "en") or not desc.strip():
        return desc
    use_llm = (cfg.get("engine") == "llm"
               or (cfg.get("engine") == "auto"
                   and cfg.get("llm_api") and cfg.get("llm_key")))
    if use_llm:
        try:
            return translate(desc, cfg, "简介")
        except Exception:
            return desc
    # 免费引擎按段落分批，保证单次请求长度可控
    parts = [p for p in re.split(r"\n\s*\n", desc) if p.strip()]
    if not parts:
        parts = [desc]
    out = []
    for p in parts:
        if len(p) > 480:
            chunks = [p[i:i + 460] for i in range(0, len(p), 460)]
        else:
            chunks = [p]
        seg = []
        for c in chunks:
            try:
                seg.append(translate(c, cfg, "简介"))
            except Exception:
                seg.append(c)
        out.append("".join(seg))
    return "\n\n".join(out)
