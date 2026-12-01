# -*- coding: utf-8 -*-
"""任务队列状态机测试（离屏，不联网、不上传）。

覆盖：限流后自动等待并重试同一条 / 暂停在处理完当前条后生效 / 停止。
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])

from mover import bili, pipeline  # noqa: E402
import app as appmod  # noqa: E402

# 避免测试期间联网 / 动真账号
bili.check_login = lambda cred: (True, "tester")
bili.load_credential = lambda: object()


def make_item(vid):
    return {
        "yt_id": vid, "url": f"https://www.youtube.com/watch?v={vid}",
        "title_orig": f"title-{vid}", "title_cn": f"标题-{vid}",
        "name": "tester", "desc_cn": "", "tags": ["音游"],
        "collection": "", "collection_create": False,
    }


def new_window(items, interval=0, rate_wait=1):
    win = appmod.MainWindow()
    win.cfg["upload_interval"] = interval
    win.cfg["rate_limit_pause_sec"] = rate_wait
    win.cred = object()
    for it in items:
        win.add_to_queue(it)
    return win


def wait_until(fn, timeout=30, step=0.1):
    end = time.time() + timeout
    while time.time() < end:
        app.processEvents()
        if fn():
            return True
        time.sleep(step)
    return False


def test_rate_limit_retry():
    calls = []
    limited = {"done": False}

    def fake_execute(item, cfg, cred, log=None, progress=None):
        calls.append(item["yt_id"])
        if item["yt_id"] == "b" and not limited["done"]:
            limited["done"] = True
            raise RuntimeError("B站接口错误 -799: 请求过于频繁")
        if progress:
            progress("下载", 50, "")
            progress("上传", 100, "")
        return {"bv": "BV" + item["yt_id"], "aid": 1}

    pipeline.execute = fake_execute
    items = [make_item(x) for x in ("a", "b", "c")]
    win = new_window(items, rate_wait=1)
    win.do_start_queue()
    ok = wait_until(lambda: not win.queue_running, timeout=30)
    assert ok, "队列没有在预期时间内结束"
    assert calls == ["a", "b", "b", "c"], calls
    assert not win.task_items, f"成功后卡片应移除，剩 {list(win.task_items)}"
    print("PASS test_rate_limit_retry", calls)


def test_pause_between_items():
    calls = []

    def fake_execute(item, cfg, cred, log=None, progress=None):
        calls.append(item["yt_id"])
        time.sleep(0.4)
        return {"bv": "BV" + item["yt_id"], "aid": 1}

    pipeline.execute = fake_execute
    items = [make_item(x) for x in ("a", "b", "c")]
    win = new_window(items)
    win.do_start_queue()
    assert wait_until(lambda: len(calls) >= 1, timeout=10)
    win.toggle_pause_queue()
    n = len(calls)
    time.sleep(1.5)
    app.processEvents()
    assert len(calls) == n, f"暂停后不应继续处理：{calls}"
    assert win.queue_running, "暂停不是停止，队列应还在运行"
    win.toggle_pause_queue()
    assert wait_until(lambda: not win.queue_running, timeout=20)
    assert calls == ["a", "b", "c"], calls
    print("PASS test_pause_between_items", calls)


def test_stop():
    calls = []

    def fake_execute(item, cfg, cred, log=None, progress=None):
        calls.append(item["yt_id"])
        time.sleep(0.3)
        return {"bv": "BV" + item["yt_id"], "aid": 1}

    pipeline.execute = fake_execute
    items = [make_item(x) for x in ("a", "b", "c", "d")]
    win = new_window(items)
    win.do_start_queue()
    assert wait_until(lambda: len(calls) >= 1, timeout=10)
    win.stop_queue()
    assert wait_until(lambda: not win.queue_running, timeout=15)
    assert len(calls) < 4, f"停止后不应继续处理：{calls}"
    print("PASS test_stop", calls)


def test_rate_limit_detection():
    win = new_window([])
    assert win._is_rate_limited(RuntimeError("B站接口错误 -799: 请求过于频繁"))
    assert win._is_rate_limited(RuntimeError("code 406 风控"))
    assert win._is_rate_limited(RuntimeError("上传视频过快，请稍后重试"))
    assert not win._is_rate_limited(RuntimeError("文件不存在"))
    print("PASS test_rate_limit_detection")


if __name__ == "__main__":
    test_rate_limit_detection()
    test_rate_limit_retry()
    test_pause_between_items()
    test_stop()
    print("ALL PASS")
