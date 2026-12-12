#!/usr/bin/env python3
"""Isolated kernel-symbol correctness experiment; reference run 48035346729."""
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

BASELINE = {
    "bakasu": "ed3c98302882e9e47b03e71586962d9dd4d151ec",
    "susfs": "cb89482cbbb7c491983bc55a705ee1cfcdb9d531",
    "nomount": "efa2e5f84710c38342c37e9b1d21a71d2756d50d",
    "baseband_guard": "a5b57f15d6b597a1bd157c42330fe80020b1d628",
    "autofdo": "1f0e3cc3aee75024821db84aff395f82d9d77195",
    "vpnhide": "6022782536db4febb159e57a4efa957c1a3512ee",
}
UPSTREAM = "05d29980a18ef703af89f7d309d853f65bca6541"

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def resolve(w):
    inputs = json.loads(os.environ["BUILD_INPUTS_JSON"])
    require(inputs["ksu_type"] == "ReSukiSU" and inputs["SUSFS"]
            and not inputs["github_release"], "R1 requires ReSukiSU + SUSFS, no release")
    result, exports = {}, {}
    for name, (url, ref, env, _) in d.DYNAMIC.items():
        row = dict(enabled=d.enabled(name, inputs), repository=url, requested_ref=ref)
        if row["enabled"]:
            row.update(commit=BASELINE[name], resolution_policy="frozen_reference",
                       reference_run=48035346729)
            exports[env] = BASELINE[name]
            if name == "vpnhide":
                row.update(requested_ref="refs/tags/v3.1.1", release_tag="v3.1.1")
                exports["VPNHIDE_TAG"] = "v3.1.1"
        result[name] = row
    d.dump(w / "production-evidence/dynamic-resolved.json", result)
    with Path(os.environ["GITHUB_ENV"]).open("a") as f:
        for k, v in exports.items():
            f.write(f"{k}={v}\n")
    print(json.dumps(result, indent=2))

# Source identities verified against the successful December 8 build inputs.
RULES = {
    "KernelSU/kernel/manager/pkg_observer.c": (
        "c364594f76ec6ad46dbf1255111aad8cd2035e372ab631a93a8cfc78c00977d5",
        {"g": ("ksu_fsnotify_group", 8), "g_watch": ("ksu_watch_dir_data_system", 3)}),
    "KernelSU/kernel/compat/kernel_compat.h": (
        "080538111a2a85aeb5753f5b69d4121ec59e6c45fdf812619a3a7c911e0d541d",
        {"get_user_arg_ptr": ("ksu_get_user_arg_ptr", 1)}),
    "KernelSU/kernel/preinit/preinit.c": (
        "cbc553aeb19bf59307c1130dae66d70546974eba4f01e85fec8e4cc21a2c230b",
        {"get_user_arg_ptr": ("ksu_get_user_arg_ptr", 1)}),
    "KernelSU/kernel/runtime/ksud_integration.c": (
        "7874d7dd10eed9d6c596c79e07c9faab654994f7dea48ee2a2b238dd0b9b7481",
        {"get_user_arg_ptr": ("ksu_get_user_arg_ptr", 3)}),
    "KernelSU/kernel/sulog/event.c": (
        "08ec3f96e86992b45ad2ef6fc5d5a3f4a391f893ca0dfc9cf40d3708c93245db",
        {"get_user_arg_ptr": ("ksu_get_user_arg_ptr", 1)}),
    "fs/susfs.c": (
        "1ab3d666226169d12520db2536421b3e6804994eab934e946150781d11996e64",
        {"g": ("susfs_fsnotify_group", 7), "g_watch": ("susfs_watch_dir_data_media_0", 7)}),
}
HOST = "scripts/kallsyms.c"
HOST_HASH = "6f5a03f02fb7f0b807d046629a86fd7797c0abea59ac9280f027d2603b010c67"
REMOVED = {"g", "g_watch", "get_user_arg_ptr"}
ADDED = {"ksu_fsnotify_group", "ksu_get_user_arg_ptr", "ksu_watch_dir_data_system",
         "susfs_fsnotify_group", "susfs_watch_dir_data_media_0"}

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def replace_list(src):
    pattern = r"(static const char \* const ksu_susfs_prefixes\[\] = \{\n)(.*?)(\t\tNULL\n\t\};)"
    m = re.search(pattern, src, re.S)
    require(m is not None, "missing expected list")
    names = re.findall(r'^\t\t"([^"\n]+)",$', m[2], re.M)
    require(len(names) == len(set(names)) == 520 and REMOVED <= set(names)
            and not (ADDED & set(names)), "unexpected list")
    new = sorted((set(names) - REMOVED) | ADDED)
    require(len(new) == 522, "unexpected new list")
    return src[:m.start(2)] + "".join(f'\t\t"{x}",\n' for x in new) + src[m.end(2):]

def host_test(before, after):
    with tempfile.TemporaryDirectory(prefix="susfs-r1-") as tmp:
        tmp = Path(tmp)
        symbols = ["_text", "_stext", "schedule", "g", "g", "g_watch",
                   "get_user_arg_ptr", "get_user_pages", "get_task_mm",
                   "generic_file_read_iter", "gpio_to_desc", "_etext", "_end"]
        mp = tmp / "test.map"
        mp.write_text("".join(f"{0x100000+i*32:016x} T {x}\n" for i, x in enumerate(symbols)))
        results = []
        for label, src in (("before", before), ("after", after)):
            source, binary = tmp / (label + ".c"), tmp / label
            source.write_text(src)
            subprocess.run(["cc", "-O2", str(source), "-o", str(binary)], check=True)
            data = subprocess.check_output([str(binary), "--all-symbols", "--base-relative",
                                            "--ksu-susfs-symbol-hide", str(mp)], text=True)
            counts = collections.Counter(re.findall(r"/\* [A-Za-z]([^*]+?) \*/", data))
            results.append({name: counts[name] for name in sorted(REMOVED)})
        require(results[0] == dict.fromkeys(REMOVED, 0), "reference collision not reproduced")
        require(results[1] == {"g": 2, "g_watch": 1, "get_user_arg_ptr": 1},
                "legitimate symbols not preserved")
        return {"before": results[0], "after": results[1]}

def apply(w):
    root = w / "kernel_workspace/common"
    require(os.environ["BAKA_SHA"] == BASELINE["bakasu"]
            and os.environ["SUSFS_SHA"] == BASELINE["susfs"], "unexpected source revisions")
    require(d.run("git", "-C", str(root / "KernelSU"), "rev-parse", "HEAD") == BASELINE["bakasu"],
            "unexpected BakaSU checkout")
    changes = {}
    for path, (expected, rules) in RULES.items():
        src = (root / path).read_text()
        require(digest(src) == expected, f"source identity mismatch: {path}")
        new = src
        # The earlier occurrences of 'g' in susfs.c are in e.g. comments.
        if path == "fs/susfs.c":
            cut = new.index("static struct fsnotify_group *g;")
        else:
            cut = 0
        prefix, body = new[:cut], new[cut:]
        for old, (replacement, expected_count) in rules.items():
            body, n = re.subn(r"\b" + re.escape(old) + r"\b", replacement, body)
            require(n == expected_count, f"{path}: {old} count {n}, expected {expected_count}")
        changes[path] = (src, prefix + body)
    src = (root / HOST).read_text()
    require(digest(src) == HOST_HASH, "unexpected patched host kallsyms source")
    new = replace_list(src)
    test = host_test(src, new)
    changes[HOST] = (src, new)
    evidence = {"upstream_commit": UPSTREAM, "reference_run": 48035346729,
                "host_regression": test, "files": {}}
    for path, (old, new) in changes.items():
        (root / path).write_text(new)
        evidence["files"][path] = {"before_sha256": digest(old), "after_sha256": digest(new)}
    d.dump(w / "experiment-evidence/susfs-collision-r1-source.json", evidence)
    print("SUSFS_COLLISION_R1_SOURCE_AND_HOST_PASS", json.dumps(test))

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
        if name in REMOVED:
            found[name] += 1
    mp = collections.Counter()
    for line in (w / "kout/System.map").read_text().splitlines():
        p = line.split()
        if len(p) == 3 and p[2] in REMOVED:
            mp[p[2]] += 1
    ev = {"symbol_count": count, "system_map": {k: mp[k] for k in sorted(REMOVED)},
          "runtime_kallsyms": {k: found[k] for k in sorted(REMOVED)}}
    d.dump(w / "experiment-evidence/susfs-collision-r1-linked.json", ev)
    print(json.dumps(ev, indent=2))
    require(found["g"] >= 2 and found["get_user_arg_ptr"] >= 1,
            "known legitimate symbols not recovered in linked kernel")
    require(all(found[k] == mp[k] for k in REMOVED),
            "linked kallsyms and System.map differ for test names")
    print("SUSFS_COLLISION_R1_LINKED_PASS")

if __name__ == "__main__":
    action, path = sys.argv[1:]
    {"resolve": resolve, "apply": apply, "linked": linked}[action](Path(path))
