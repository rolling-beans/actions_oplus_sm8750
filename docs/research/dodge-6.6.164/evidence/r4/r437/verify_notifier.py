#!/usr/bin/env python3
"""Verify the alarm and OCP notification constants in the R4.26 crDroid reference."""
from pathlib import Path
import hashlib
import json
import runpy
import struct
import sys

if not __debug__:
    raise RuntimeError("Run without -O")


def inspect(elf):
    digest = hashlib.sha256(elf).hexdigest()
    assert digest == "b47506c8f97e3ce06cb46887cea012f69001439e7abc10fa18036cfebe65756f"
    assert elf[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", elf, 18)[0] == 183
    off, = struct.unpack_from('<Q', elf, 40)
    step, count, stringid = struct.unpack_from('<HHH', elf, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', elf, off + i * step) for i in range(count)]

    def string(section, start):
        start += sections[section][4]
        return elf[start:elf.index(b'\0', start)].decode()

    def symbol(i):
        start = table[4] + i * 24
        name, _, _, ndx, value, size = struct.unpack_from('<IBBHQQ', elf, start)
        return string(table[6], name), ndx, value, size

    names = {string(stringid, row[0]): row for row in sections}
    table = names['.symtab']
    note = names[".note.gnu.build-id"]
    note_sha = hashlib.sha256(elf[note[4]:note[4]+note[5]]).hexdigest()
    assert table[9] == 24
    funcs = [symbol(i) for i in range(table[5] // 24)]
    checked = {}
    for handler, event in (("ocp_notifier_handler", 2), ("alarm_notifier_handler", 1)):
        (_, target, base, size), = [s for s in funcs if s[0] == handler]
        calls = {}
        for sec in sections:
            if sec[1] != 4 or sec[7] != target:
                continue
            assert sections[sec[6]] == table and sec[9] == 24
            for pos in range(sec[4], sec[4] + sec[5], 24):
                where, info, addend = struct.unpack_from("<QQq", elf, pos)
                if base <= where < base + size and info & 0xffffffff == 283:
                    calls[where] = funcs[info >> 32][0]
        site, = [k for k, v in calls.items() if v == "regulator_notifier_call_chain"]
        assert calls[site - 16] == "idr_find"
        # This build has CBZ X0, MOV X2, XZR, MOV W1, #event, BL.
        code = struct.unpack_from("<4I", elf, sections[target][4] + site - 12)
        assert code[0] == 0xb4000080 and code[1] == 0xaa1f03e2
        assert code[2] == 0x52800001 | (event << 5) and code[3] == 0x94000000
        checked[handler] = dict(section_offset=hex(site), event=event)
    return dict(module_bytes=len(elf), module_sha256=digest, build_id_note_sha256=note_sha, calls=checked)


def main(path):
    ref = runpy.run_path(str(Path(__file__).resolve().parents[1] / "r426" / "compare_factory.py"))
    assert path.is_file() and path.stat().st_size == 100663296
    assert hashlib.sha256(path.read_bytes()).hexdigest() == ref["PINS"]["crdroid"]["vendor_boot.img"]
    matches = [b for n, b in ref["cpio"](ref["ramdisk"](path)) if n == "lib/modules/qti-ocp-notifier.ko"]
    assert len(matches) == 1
    print(json.dumps(inspect(matches[0]), sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
