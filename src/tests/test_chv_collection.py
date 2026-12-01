# -*- coding: utf-8 -*-
"""离屏测试：按频道拉取时，每行默认使用顶部选定的合集。"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])

from mover import bili  # noqa: E402
bili.check_login = lambda c: (True, "t")
bili.load_credential = lambda: object()

import app as appmod  # noqa: E402
from widgets import collection_text  # noqa: E402


def make():
    w = appmod.MainWindow()
    w.collections = ["合集A", "合集B"]
    w._populate_collection_combo(w.chv_collection)
    w.chv_collection.setCurrentText("合集A")
    return w


def item_for(iid):
    return {"yt_id": iid, "url": f"https://x/{iid}", "title_orig": f"t-{iid}",
            "uploader": "u", "handled": False}


def row_combo(w, iid):
    for r in range(w.chv_tree.rowCount()):
        from widgets import row_iid
        if row_iid(w.chv_tree, r) == iid:
            return w.chv_tree.cellWidget(r, 5)
    return None


def test_new_rows_default_to_top_collection():
    w = make()
    w._add_chv_row("v1", dict(item_for("v1")))
    combo = row_combo(w, "v1")
    assert collection_text(combo) == "合集A", collection_text(combo)
    print("PASS test_new_rows_default_to_top_collection")


def test_top_change_syncs_untouched_rows():
    w = make()
    w._add_chv_row("v1", dict(item_for("v1")))
    w.chv_collection.setCurrentText("合集B")
    app.processEvents()
    assert collection_text(row_combo(w, "v1")) == "合集B", collection_text(row_combo(w, "v1"))
    print("PASS test_top_change_syncs_untouched_rows")


def test_manual_choice_not_overwritten():
    w = make()
    w._add_chv_row("v1", dict(item_for("v1")))
    w._add_chv_row("v2", dict(item_for("v2")))
    # 手动把 v2 改成合集B
    c2 = row_combo(w, "v2")
    c2.setCurrentText("合集B")
    w.chv_collection.setCurrentText("合集B")
    app.processEvents()
    # v1 跟随顶部 → 合集B；v2 保持手动值 合集B
    assert collection_text(row_combo(w, "v1")) == "合集B"
    assert collection_text(row_combo(w, "v2")) == "合集B"
    # 顶部改成空，v1 跟随清空，v2 因为手动过仍是 合集B
    w.chv_collection.setCurrentIndex(0)
    app.processEvents()
    assert collection_text(row_combo(w, "v1")) == "", collection_text(row_combo(w, "v1"))
    assert collection_text(row_combo(w, "v2")) == "合集B", collection_text(row_combo(w, "v2"))
    print("PASS test_manual_choice_not_overwritten")


if __name__ == "__main__":
    test_new_rows_default_to_top_collection()
    test_top_change_syncs_untouched_rows()
    test_manual_choice_not_overwritten()
    print("ALL PASS")
