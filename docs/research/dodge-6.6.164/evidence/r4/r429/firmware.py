#!/usr/bin/env python3
"""Offline structural comparison of the two known config images only.
Usage: python3 -B firmware.py xbl_config_b.img aop_config_b.img
Table layout follows kernel_research R6 (see R4.29 for the pinned reference).
"""
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys
import zlib

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

dt = runpy.run_path(str(Path(__file__).resolve().parents[1] / "r424" / "compare.py"))
XBL = "3a1c10e8ed1da0450ee0ed5ba8893bc284b11bdbda3f8c884d861e9c53b40c5d"
AOP = "1742966b31d510a5a8547e3197b9895fbc69f31326f437e0dc5c66fc4d8f0fb5"


def checked(path, expected, size):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
        raise ValueError("Expected a regular file of the pinned size")
    buf = path.read_bytes()
    if hashlib.sha256(buf).hexdigest() != expected:
        raise ValueError("Unexpected input hash")
    return buf


def spmi(buf):
    # These are both Pakala DTs in the pinned image. No assumption of selection.
    result = []
    for off in (0x604, 0x8708):
        size, = struct.unpack_from(">I", buf, off + 4)
        tree = dt["parse"](buf[off:off+size])
        assert dt["st"](tree["/"]["compatible"]) == "qcom,pakala"
        bus = "/soc/spmi_bus@c400000"
        entries = {}
        for path, row in tree.items():
            if path.rpartition("/")[0] != bus:
                continue
            if dt["st"](row.get("compatible", b"")) != "qcom,spmi-pmic":
                continue
            sid, = dt["u"](row["reg"])
            assert hex(sid) not in entries and "status" not in row
            entries[hex(sid)] = path.rsplit("/", 1)[-1]
        assert len(entries) == 12
        assert entries["0xc"] == "pm8010@c" and entries["0xd"] == "pm8010@d"
        assert entries["0x4"] == "luminous@4"
        result.append(dict(fdt_offset=off, nodes=len(tree), declared=entries))
    assert result[0]["declared"] == result[1]["declared"]
    return result


def topology(buf):
    # Map only file-backed PT_LOAD ranges of this exact ELF32 configuration.
    assert buf[:6] == b"\x7fELF\x01\x01"
    assert struct.unpack_from("<H", buf, 18)[0] == 243
    word = lambda i: struct.unpack_from("<I", buf, i)[0]
    step, count = struct.unpack_from("<HH", buf, 42)
    spans = []
    for i in range(count):
        kind, pos, va, _, length = struct.unpack_from("<5I", buf, word(28) + i*step)
        if kind == 1:
            assert pos + length <= len(buf)
            spans.append((va, va+length, pos))

    def ptr(offset):
        address = word(offset)
        target, = [pos+address-beg for beg, end, pos in spans if beg <= address < end]
        return target

    def resource_name(record):
        s = ptr(record)
        return buf[s:buf.index(b"\0", s, s+32)].decode("ascii")

    def prop(at, name):
        assert word(at) == zlib.crc32(("PM_PROP_" + name).encode())
        return ptr(at+4)

    assert ptr(0x1000) == 0x126c and word(0x1004) == 5 and word(0x1008) == 0x00a0da7a
    rows = {}
    locations = {}
    for kind, at, num in (("SMPS", 0x11d4, 0x124c), ("LDO", 0x11ec, 0x1254),
                          ("BOB", 0x1204, 0x125c)):
        rs = prop(at, kind + "_RSRC")
        dep = prop(at+8, kind + "_DEP")
        counts = prop(num, kind + "_NUM")
        for chip in range(14):
            times = word(counts + 4*chip)
            assert times <= 32
            for index in range(1, times+1):
                rec = ptr(rs+4*chip) + index*8
                dependency = ptr(dep+4*chip) + index*16
                name = resource_name(rec)
                assert name not in rows and rec not in locations
                rows[name] = (rec, dependency)
                locations[rec] = name
    assert len(rows) == 93
    parents = {}
    for name in (["ldok6", "ldob4", "ldob11", "ldob12", "ldob13"] +
                 [f"ldo{group}{i}" for group in "mn" for i in range(1, 8)]):
        rec, dep = rows[name]
        parent = locations[ptr(dep)]
        _, reverse = rows[parent]
        children = ptr(reverse+4)
        size = word(reverse+8)
        assert 0 < size <= len(rows)
        assert sum(ptr(children+i*4) == rec for i in range(size)) == 1
        parents[name] = parent
    g3 = rows["smpg3"][1]
    assert word(g3+8) == 10
    members = [locations[ptr(ptr(g3+4)+4*i)] for i in range(10)]
    assert len(set(members)) == 10
    assert all(ptr(rows[c][1]) == rows["smpg3"][0] for c in members)
    assert {"ldok6", "ldon6", "ldom5", "ldom6", "ldob4", "ldob12"} <= set(members)
    return dict(resources=len(rows), parents=parents, smpg3_children=members)


def main(xbl, aop):
    print(json.dumps(dict(xbl=spmi(checked(xbl, XBL, 409600)),
                          aop=topology(checked(aop, AOP, 524288))), indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
