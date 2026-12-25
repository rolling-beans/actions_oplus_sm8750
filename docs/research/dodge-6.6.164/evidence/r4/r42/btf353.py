#!/usr/bin/env python3
"""Compare the complete bytes, array records and incoming base-type references."""
from pathlib import Path
import json
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "r3/r33"))
from compare_btf import digest, need, read_btf

FILES = ("experiment-evidence/vmlinux.btf", "experiment-evidence/btf-layouts.json")
ROWS = [(4508, 174420, 369, 371), (4516, 174648, 409, 411), (65127, 2317704, 438, 440)]


def bytes_delta(old, new):
    need(len(old) == len(new) == 7116294, "BTF length")
    positions = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    need(positions == [i for _, i, _, _ in ROWS], "unexpected BTF change")
    return positions


def inspect(data, side):
    edges = [None]
    info, strings, _, _ = read_btf(data, collect=edges)
    need(info["types"] == 164541 and info["str_len"] == 2925418, "type or string count")
    _, _, _, h, t, n, s, m = struct.unpack_from("<HBBIIIII", data)
    need((h, t, s) == (24, 0, n), "section boundaries")
    targets = {k for k, *_ in ROWS}
    need(not any(targets.intersection(links) for _, _, links in edges[1:]), "incoming edge")
    # Walk record boundaries explicitly. Check type names and element sizes too.
    p = h + t
    arrays = {}
    for tid in range(1, len(edges)):
        name, kind, value = struct.unpack_from("<III", data, p)
        k = (kind >> 24) & 31
        if tid in (5, 7):
            typ = strings[name:strings.index(0, name)]
            need((k, typ, value) == ((1, b"int", 4) if tid == 5 else (1, b"char", 1)), "base")
        if tid == 26:
            need((k, value) == (10, 7), "const char")
        if tid in targets:
            elem, index, length = struct.unpack_from("<III", data, p+12)
            need((name, kind, value, elem, index) == (0, 3 << 24, 0, 26, 5), "array")
            arrays[tid] = (p+20, length)
        p += 12 + {1: 4, 3: 12, 14: 4, 17: 4}.get(k, 0)
        p += (kind & 65535) * {4: 12, 5: 12, 6: 8, 13: 8, 15: 12, 19: 12}.get(k, 0)
    need(p == h+t+n and arrays == {k: (pos, b if side else a) for k, pos, a, b in ROWS}, "records")
    return dict(**info, type_sha256=digest(data[h+t:p]), strings_sha256=digest(strings),
                incoming_references=0)


def compare(old, new):
    a, b = [(p / FILES[0]).read_bytes() for p in (old, new)]
    diff = bytes_delta(a, b)
    aa, bb = [json.loads((p / FILES[1]).read_bytes()) for p in (old, new)]
    need(aa.pop("btf_sha256") == digest(a) and bb.pop("btf_sha256") == digest(b)
         and aa == bb and len(aa["layouts"]) == 35, "layouts")
    return dict(before=inspect(a, False), after=inspect(b, True), equal_selected_layouts=35,
                different_bytes=len(diff), offsets_zero_based=True,
                arrays=[dict(id=k, nelems_offset=i, old=x, new=y) for k, i, x, y in ROWS])


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
