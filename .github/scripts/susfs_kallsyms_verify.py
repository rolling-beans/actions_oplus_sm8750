#!/usr/bin/env python3
"""Verify upstream preservation of known ordinary kallsyms names; never patch kernel sources."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

import dependency_versions as d

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

CHECK_NAMES = {"g", "g_watch", "get_user_arg_ptr"}

TARGET_COUNTS = {"g": 2, "g_watch": 1, "get_user_arg_ptr": 1}
CONTROL_NAMES = ("schedule", "get_user_pages", "get_task_mm",
                 "generic_file_read_iter", "gpio_to_desc")

def host_probe(src, use_filter):
    """Exercise the actual host generator, not just its list of strings."""
    with tempfile.TemporaryDirectory(prefix="susfs-symbol-check-") as tmp:
        tmp = Path(tmp)
        symbols = ["_text", "_stext", "g", "g", "g_watch", "get_user_arg_ptr",
                   *CONTROL_NAMES, "_etext", "_end"]
        mp = tmp / "test.map"
        mp.write_text("".join(f"{0x100000+i*32:016x} T {x}\n" for i, x in enumerate(symbols)))
        source, binary = tmp / "kallsyms.c", tmp / "kallsyms"
        source.write_text(src)
        subprocess.run(["cc", "-O2", str(source), "-o", str(binary)], check=True)
        args = [str(binary), "--all-symbols", "--base-relative"]
        if use_filter:
            args.append("--ksu-susfs-symbol-hide")
        data = subprocess.check_output([*args, str(mp)], text=True)
        counts = collections.Counter(re.findall(r"/\* [A-Za-z]([^*]+?) \*/", data))
        require(all(counts[name] == 1 for name in CONTROL_NAMES),
                "ordinary control symbols were lost")
        return {name: counts[name] for name in sorted(CHECK_NAMES)}

def source(w):
    root = w / "kernel_workspace/common"
    inputs = json.loads(os.environ["BUILD_INPUTS_JSON"])
    require(inputs["ksu_type"] == "ReSukiSU" and inputs["SUSFS"],
            "verification is reviewed only for ReSukiSU + SUSFS")
    resolved = d.load_resolved(w, inputs)
    for name in ("bakasu", "susfs"):
        _, _, env, path = d.DYNAMIC[name]
        expected = resolved[name]["commit"]
        require(d.run("git", "-C", str(w / path), "rev-parse", "HEAD") == expected
                and os.environ[env] == expected, f"unexpected {name} checkout")
    src = (root / "scripts/kallsyms.c").read_text()
    link = (root / "scripts/link-vmlinux.sh").read_text()
    flag = "--ksu-susfs-symbol-hide" in link
    found = host_probe(src, flag)
    passed = found == TARGET_COUNTS
    evidence = {"status": "PASS" if passed else "FAIL",
                "bakasu_commit": resolved["bakasu"]["commit"],
                "susfs_commit": resolved["susfs"]["commit"],
                "host_filter_option_in_link": flag,
                "host_regression": found,
                "expected": TARGET_COUNTS,
                "host_source_sha256": hashlib.sha256(src.encode()).hexdigest()}
    d.dump(w / "experiment-evidence/susfs-kallsyms-source.json", evidence)
    require(passed, "upstream kallsyms regression; review source, no local correction applied")
    print("SUSFS_KALLSYMS_SOURCE_PASS", json.dumps(found))


def linked(w):
    # Check actual linked kallsyms names rather than merely the input System.map.
    elf = (w / "kout/vmlinux").read_bytes()
    require(elf[:6] == b"\x7fELF\x02\x01", "expected ELF64 little-endian vmlinux")
    phoff = struct.unpack_from("<Q", elf, 32)[0]
    entsize, nseg = struct.unpack_from("<HH", elf, 54)
    loads = []
    for i in range(nseg):
        typ, flags, off, vaddr, _, filesz, _, _ = struct.unpack_from("<IIQQQQQQ", elf, phoff+i*entsize)
        if typ == 1 and filesz:
            loads.append((vaddr, off, filesz))
    names = {"kallsyms_num_syms", "kallsyms_names", "kallsyms_token_table", "kallsyms_token_index"}
    addresses = {}
    out = subprocess.check_output(["llvm-nm", "--defined-only", str(w / "kout/vmlinux")], text=True)
    for line in out.splitlines():
        p = line.split()
        if len(p) == 3 and p[2] in names:
            require(p[2] not in addresses, "duplicate kallsyms metadata symbol")
            addresses[p[2]] = int(p[0], 16)
    require(set(addresses) == names, "missing linked kallsyms metadata")
    def offset(name):
        addr = addresses[name]
        for vaddr, off, size in loads:
            if vaddr <= addr < vaddr + size:
                return off + addr - vaddr
        raise RuntimeError("symbol outside file-backed segment: " + name)
    count = struct.unpack_from("<I", elf, offset("kallsyms_num_syms"))[0]
    require(0 < count < 2_000_000, "implausible symbol count")
    ti, tt = offset("kallsyms_token_index"), offset("kallsyms_token_table")
    tokens = []
    for v in struct.unpack_from("<256H", elf, ti):
        end = elf.index(0, tt+v)
        tokens.append(elf[tt+v:end])
    pos = offset("kallsyms_names")
    found = collections.Counter()
    for _ in range(count):
        size = elf[pos]
        pos += 1
        if size & 128:
            size = (size & 127) | (elf[pos] << 7)
            pos += 1
        require(0 < size <= 0x3fff, "invalid compressed symbol length")
        sym = b"".join(tokens[x] for x in elf[pos:pos+size])
        pos += size
        name = sym[1:].decode("ascii", errors="replace")
        if name in CHECK_NAMES:
            found[name] += 1
    mp = collections.Counter()
    for line in (w / "kout/System.map").read_text().splitlines():
        p = line.split()
        if len(p) == 3 and p[2] in CHECK_NAMES:
            mp[p[2]] += 1
    ev = {"symbol_count": count, "system_map": {k: mp[k] for k in sorted(CHECK_NAMES)},
          "linked_kallsyms": {k: found[k] for k in sorted(CHECK_NAMES)}}
    d.dump(w / "experiment-evidence/susfs-kallsyms-linked.json", ev)
    print(json.dumps(ev, indent=2))
    if os.environ.get("REVIEWED_DEFAULT") == "true":
        require(found["g"] >= 2 and found["get_user_arg_ptr"] >= 1,
                "known legitimate symbols not recovered in linked kernel")
    require(all(found[k] == mp[k] for k in CHECK_NAMES),
            "linked kallsyms and System.map differ for test names")
    print("SUSFS_KALLSYMS_LINKED_PASS")

if __name__ == "__main__":
    action, path = sys.argv[1:]
    {"source": source, "linked": linked}[action](Path(path))
