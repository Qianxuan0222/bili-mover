# -*- coding: utf-8 -*-
"""从原版 exe 中提取图标，生成 icon.ico（给新打包用），并打印资源结构。"""
import hashlib
import os
import struct
import sys

import pefile

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "B站音游搬运助手.exe")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icon.ico")


def load_resources(path):
    pe = pefile.PE(path, fast_load=False)
    icons = {}      # id -> raw bytes
    groups = {}     # id -> grp bytes
    for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if entry.id == 3:   # RT_ICON
            for ent2 in entry.directory.entries:
                for ent3 in ent2.directory.entries:
                    d = ent3.data.struct
                    icons[ent2.id] = pe.get_data(d.OffsetToData, d.Size)
        elif entry.id == 14:  # RT_GROUP_ICON
            for ent2 in entry.directory.entries:
                for ent3 in ent2.directory.entries:
                    d = ent3.data.struct
                    groups[ent2.id] = pe.get_data(d.OffsetToData, d.Size)
    pe.close()
    return icons, groups


def build_ico(grp, icons):
    reserved, itype, count = struct.unpack("<HHH", grp[:6])
    entries = []
    for i in range(count):
        off = 6 + i * 14
        w, h, cc, res, planes, bpp, size, nid = struct.unpack("<BBBBHHIH", grp[off:off + 14])
        entries.append((w, h, cc, res, planes, bpp, icons[nid]))
    header = struct.pack("<HHH", 0, 1, len(entries))
    dir_size = 6 + 16 * len(entries)
    offset = dir_size
    dir_entries = b""
    data = b""
    for w, h, cc, res, planes, bpp, raw in entries:
        dir_entries += struct.pack("<BBBBHHII", w, h, cc, res, planes, bpp, len(raw), offset)
        offset += len(raw)
        data += raw
    return header + dir_entries + data, [(w, h, bpp, len(raw)) for (w, h, cc, res, planes, bpp, raw) in entries]


if __name__ == "__main__":
    icons, groups = load_resources(SRC)
    print("RT_ICON:", len(icons), "ids:", sorted(icons)[:12])
    print("RT_GROUP_ICON:", len(groups), "ids:", sorted(groups))
    if not groups:
        print("没有图标资源")
        sys.exit(1)
    # 选条目最多的那一组
    best = max(groups, key=lambda gid: struct.unpack("<H", groups[gid][4:6])[0])
    ico, meta = build_ico(groups[best], icons)
    with open(OUT, "wb") as f:
        f.write(ico)
    print("group", best, "entries:", meta)
    print("wrote", OUT, len(ico), "bytes md5", hashlib.md5(ico).hexdigest())
