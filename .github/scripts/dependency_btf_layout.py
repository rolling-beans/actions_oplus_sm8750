#!/usr/bin/env python3
"""Read linked arm64 ELF BTF without modifying the Image or trusting type IDs."""
import hashlib
import json
from pathlib import Path
import struct
import sys
from dependency_btf_parser import BTF, MAX_SOURCE_BYTES

REQUIRED = {"task_struct", "sched_entity", "rq", "cfs_rq", "task_group", "cgroup",
            "module", "sk_buff", "net_device", "sock", "bpf_map", "bpf_prog",
            "gendisk", "file", "inode", "mm_struct", "vm_area_struct", "cred"}
OPTIONAL = {"icc_path", "bio", "request", "ZSTD_CCtx_s", "ZSTD_CCtx_params_s", "ZSTD_CDict_s", "ZSTD_DCtx_s",
            "ZSTD_DDict_s", "ZSTD_MatchState_t", "ZSTD_inBuffer_s", "ZSTD_outBuffer_s", "zstd_ctx",
            "LZ4_stream_t_internal", "LZ4_streamHC_t_internal", "LZ4_streamDecode_t_internal"}

def read_btf(elf):
    with elf.open("rb") as f:
        ident = f.read(64)
        if ident[:6] != b"\x7fELF\x02\x01" or len(ident) != 64:
            raise ValueError("expected little-endian ELF64")
        h = struct.unpack_from("<16sHHIQQQIHHHHHH", ident)
        if h[2] != 183:
            raise ValueError("expected AArch64 vmlinux")
        offset, entsize, n, stridx = h[6], h[11], h[12], h[13]
        if entsize != 64 or not 0 < stridx < n or n > 65535:
            raise ValueError("unsupported ELF section table")
        def section(i):
            f.seek(offset + i * entsize)
            return struct.unpack("<IIQQQQIIQQ", f.read(entsize))
        strings = section(stridx)
        if strings[5] > 4 * 1024 * 1024:
            raise ValueError("oversized section name table")
        f.seek(strings[4])
        names = f.read(strings[5])
        found = []
        for i in range(n):
            sec = section(i)
            name = names[sec[0]:].split(b"\0", 1)[0]
            if name == b".BTF":
                if not 0 < sec[5] <= MAX_SOURCE_BYTES:
                    raise ValueError("invalid BTF section size")
                f.seek(sec[4])
                raw = f.read(sec[5])
                if len(raw) != sec[5]:
                    raise ValueError("truncated BTF section")
                found.append(raw)
        if len(found) != 1:
            raise ValueError("expected one BTF section")
        return found[0]

def shape(btf, i, trail=(), pointer=False):
    if i == 0:
        return ["void"]
    r = btf.types[i]
    k, name, t = r["kind"], r["name"], r["size_type"]
    if i in trail:
        return ["recursive", k, name]
    if len(trail) >= 48:
        raise ValueError("BTF type shape exceeds recursion limit")
    trail = (*trail, i)
    if k == 1:
        return [k, name, t, r["data"].hex()]
    if k in (4, 5):
        if pointer and name:
            return [k, name]
        return [k, name, t, [[n, off, width, shape(btf, typ, trail)]
                              for n, typ, off, width in r["members"]]]
    if k in (6, 19):
        # Enum entries contain string-table offsets; normalize those to names.
        fmt = "<II" if k == 6 else "<III"
        stride = struct.calcsize(fmt)
        entries = []
        for pos in range(0, len(r["data"]), stride):
            a = struct.unpack_from(fmt, r["data"], pos)
            entries.append([btf.string(a[0]), *a[1:]])
        return [k, name, t, r["flag"], entries]
    if k == 2:
        return [k, shape(btf, t, trail, pointer=True)]
    if k == 3:
        elem, _, count = r["array"]
        return [k, count, shape(btf, elem, trail)]
    if k in (8, 9, 10, 11, 18):
        return [k, name, shape(btf, t, trail, pointer=pointer)]
    if k == 13:
        # Parameter names are not ABI; compare parameter and return types.
        args = [shape(btf, struct.unpack_from("<II", r["data"], pos)[1], trail, pointer=True)
                for pos in range(0, len(r["data"]), 8)]
        return [k, shape(btf, t, trail, pointer=True), args]
    if k in (7, 16):
        return [k, name, t, r["flag"]]
    if k in (12, 14, 17):
        return [k, name, shape(btf, t, trail, pointer=pointer)]
    raise ValueError(f"unhandled reachable BTF kind {k}")

def snapshot(raw, extra_required=()):
    required = REQUIRED | set(extra_required)
    btf = BTF(raw)
    by_name = {}
    for i, r in enumerate(btf.types):
        if r and r["kind"] in (4, 5) and r["name"] in required | OPTIONAL:
            key = r["name"]
            layout = shape(btf, i)
            canonical = json.dumps(layout, ensure_ascii=False, separators=(",", ":"))
            by_name.setdefault(key, {})[canonical] = layout
    result = {name: [vals[k] for k in sorted(vals)] for name, vals in sorted(by_name.items())}
    return {"schema": 1, "btf_sha256": hashlib.sha256(raw).hexdigest(),
            "type_count": len(btf.types)-1, "missing_required": sorted(required-result.keys()),
            "missing_optional": sorted(OPTIONAL-result.keys()),
            "multiple_definitions": sorted(k for k,v in result.items() if len(v)>1),
            "layouts": result, "scope": "selected named aggregate layouts and inline fields; not complete ABI or runtime proof"}

def main():
    elf, raw_out, output = map(Path, sys.argv[1:4])
    raw = read_btf(elf)
    raw_out.write_bytes(raw)
    extra = ()
    if len(sys.argv) == 5 and sys.argv[4] == "--lz4":
        from lz4_r2 import LZ4_REQUIRED
        extra = LZ4_REQUIRED
    elif len(sys.argv) != 4:
        raise ValueError("unexpected BTF selection argument")
    data = snapshot(raw, extra)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
    print("BTF selected structures:", len(data["layouts"]), "missing required:", data["missing_required"])
    return 1 if data["missing_required"] else 0

if __name__ == "__main__":
    sys.exit(main())
