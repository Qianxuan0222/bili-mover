# -*- coding: utf-8 -*-
"""离屏单元测试：验证「筛选后全选只作用于可见行」等表格逻辑。"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402

from widgets import (  # noqa: E402
    checked_rows, make_table, row_iid, set_cell, toggle_all_visible,
)

app = QApplication([])


def build(tree, rows):
    for i, (iid, checkable) in enumerate(rows):
        tree.insertRow(i)
        if checkable:
            set_cell(tree, i, 0, "", check=True, checked=False, data=iid)
        else:
            set_cell(tree, i, 0, "", data=iid)


def test_filter_then_select_all():
    tree = make_table(["选", "状态"], [40, 100])
    build(tree, [("v1", True), ("v2", False), ("v3", True), ("v4", True)])
    # 模拟筛选：隐藏 v2（已搬运，无复选框）和 v4（未搬运但被隐藏）
    tree.setRowHidden(1, True)
    tree.setRowHidden(3, True)
    toggle_all_visible(tree, True)
    assert tree.item(0, 0).checkState().value == 2, "可见行应被勾选"
    assert tree.item(2, 0).checkState().value == 0, "被隐藏的行不应该被勾选"
    assert tree.item(1, 0).checkState().value == 0, "已搬运行不应被勾选"
    rows = checked_rows(tree)
    assert rows == [0], f"checked_rows 应只返回可见且勾选的行，实际 {rows}"
    print("PASS test_filter_then_select_all")


def test_unselect_all():
    tree = make_table(["选", "状态"], [40, 100])
    build(tree, [("v1", True), ("v2", True)])
    toggle_all_visible(tree, True)
    toggle_all_visible(tree, False)
    assert checked_rows(tree) == []
    print("PASS test_unselect_all")


def test_row_iid_and_checkable():
    tree = make_table(["选", "状态"], [40, 100])
    build(tree, [("v9", True)])
    assert row_iid(tree, 0) == "v9"
    it = tree.item(0, 0)
    from PySide6.QtCore import Qt
    assert it.flags() & Qt.ItemIsUserCheckable
    print("PASS test_row_iid_and_checkable")


if __name__ == "__main__":
    test_filter_then_select_all()
    test_unselect_all()
    test_row_iid_and_checkable()
    print("ALL PASS")
