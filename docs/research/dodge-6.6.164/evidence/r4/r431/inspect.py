#!/usr/bin/env python3
"""Read only pinned, regular XBL, XBL_CONFIG and vendor_boot files. Requires liblz4."""
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys

if not __debug__:
    raise RuntimeError("Run without -O")

here = Path(__file__).resolve().parents[1]
factory = runpy.run_path(str(here / "r426" / "compare_factory.py"))


def exact(p, size, digest):
    if p.is_symlink() or not p.is_file() or p.stat().st_size != size:
        raise ValueError("expected a regular file of the pinned size")
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("unexpected input")
    return data


def trees(raw):
    parse = factory["dt"]["parse"]
    a, b = [parse(raw[p:p + struct.unpack_from(">I", raw, p + 4)[0]])
            for p in (0x604, 0x8708)]

    def select(t, prefix):
        return {k: v for k, v in t.items() if k == prefix or k.startswith(prefix + "/")}

    buses = {}
    for bus in ("/soc/spmi_bus@c400000", "/soc/spmi_bus@c431000"):
        left, right = select(a, bus), select(b, bus)
        assert left and left.keys() == right.keys()
        changed = []
        for k in sorted(left):
            for prop in sorted(left[k].keys() | right[k].keys()):
                if left[k].get(prop) != right[k].get(prop):
                    assert prop == "phandle"
                    changed.append(k)
        buses[bus] = dict(nodes=len(left), changed_handles=changed)
    left, right = select(a, "/sw/pmic"), select(b, "/sw/pmic")
    assert all(right.get(k) == v for k, v in left.items())
    added = sorted(right.keys() - left.keys())
    access = b["/sw/pmic/arb/access"]
    assert {k for k, v in access.items() if v} == {"apps", "uefi"}
    columns = {}
    for key in ("apps", "uefi"):
        rows = list(struct.iter_unpack(">4I", access[key]))
        assert all(r[0] == 0 and r[3] == 1 for r in rows)
        columns[key] = dict(bytes=len(access[key]), groups=len(rows),
                            second=sorted({r[1] for r in rows}),
                            third_contains_one=any(r[2] == 1 for r in rows))
    return dict(buses=buses, sw_pmic_common_including_parent=len(left),
                sw_pmic_added=added, groups_of_four_cells=columns)


def reader(elf):
    # Check only the known driver for the source-level log-termination side effect.
    digest = hashlib.sha256(elf).hexdigest()
    assert digest == "bfa650c012b24a49b444d9ff0efb02c7f2eef40c926067fb7d89c609d8265734"
    assert elf[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", elf, 18)[0] == 183
    pos, = struct.unpack_from("<Q", elf, 40)
    step, count = struct.unpack_from("<HH", elf, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", elf, pos + j * step) for j in range(count)]
    table, = [s for s in sections if s[1] == 2]
    base = sections[table[6]][4]
    symbols = []
    for i in range(table[4], table[4] + table[5], 24):
        name, _, _, sec, off, size = struct.unpack_from("<IBBHQQ", elf, i)
        start = base + name
        symbols.append((elf[start:elf.index(b"\0", start)], sec, off, size))
    _, target, start, size = next(s for s in symbols if s[0] == b"bootloader_log_proc_show")
    rel = {}
    for row in sections:
        if row[1] != 4 or row[7] != target:
            continue
        assert sections[row[6]] == table and row[9] == 24
        for i in range(row[4], row[4] + row[5], 24):
            where, info, addend = struct.unpack_from("<QQq", elf, i)
            if start <= where < start + size:
                rel[where-start] = (symbols[info >> 32][0], info & 0xffffffff, addend)
    assert rel[12] == (b"bootloader_log_ram_zone", 275, 8)
    assert rel[16] == (b"bootloader_log_ram_zone", 277, 8)
    assert rel[48] == (b"seq_printf", 283, 0)
    # LDR buffer, LDR length, ADD, STURB WZR at the last byte.
    at = sections[target][4] + start
    assert struct.unpack_from("<4I", elf, at+28) == (0xf9400909, 0xf940010a, 0x8b0a0129, 0x381ff13f)
    return dict(module_sha256=digest, module_bytes=len(elf), show_bytes=size,
                zero_byte_store_offset=40, seq_printf_call_offset=48)


def audit(xbl, config, vendor):
    code = exact(xbl, 3670016, "b0326f5b6ad6a7017b73bea1d93321f75d22f104ca8a00e2b84523169abe421f")
    marker = b"PMIC found on bus: 0x%04X"
    assert code.count(marker) == 1
    data = exact(config, 409600, "3a1c10e8ed1da0450ee0ed5ba8893bc284b11bdbda3f8c884d861e9c53b40c5d")
    exact(vendor, 100663296, factory["PINS"]["crdroid"]["vendor_boot.img"])
    items = {n: v for n, v in factory["cpio"](factory["ramdisk"](vendor))
             if n in ("lib/modules/bootloader_log.ko", "lib/modules/modules.load",
                      "lib/modules/modules.load.recovery")}
    log = reader(items["lib/modules/bootloader_log.ko"])
    for suffix in ("", ".recovery"):
        names = items["lib/modules/modules.load"+suffix].decode().splitlines()
        hits = [n for n in names if Path(n).stem == "bootloader_log"]
        assert len(hits) == 1
        log["modules.load"+suffix] = hits[0]
    return dict(format_offset=hex(code.index(marker)), config=trees(data), log_reader=log)


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
