#!/usr/bin/env python3
"""Read ordinary files only. Check both stock recovery files or all nine #37 images, without flashing."""
import argparse
import ctypes
from hashlib import file_digest, sha256
import json
from pathlib import Path
import stat
from struct import unpack_from


def need(ok, what):
    if not ok:
        raise ValueError(what)


def u32(data, pos):
    return unpack_from("<I", data, pos)[0]


def legacy(data):
    need(data.startswith(bytes.fromhex("02214c18")), "expected LZ4 legacy")
    lib = ctypes.CDLL("liblz4.so.1")
    decode = lib.LZ4_decompress_safe
    decode.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    decode.restype = ctypes.c_int
    buf = ctypes.create_string_buffer(8 << 20)
    out = bytearray()
    p = 4
    while p < len(data):
        size = u32(data, p)
        p += 4
        need(0 < size <= len(data) - p, "truncated LZ4")
        got = decode(data[p:p+size], buf, size, len(buf))
        need(got > 0 and len(out) + got <= 64 << 20, "invalid LZ4")
        out.extend(buf.raw[:got])
        p += size
    return bytes(out)


def cpio(data):
    p, items = 0, {}
    while True:
        need(data[p:p+6] == b"070701", "expected newc")
        fields = [int(data[i:i+8], 16) for i in range(p+6, p+110, 8)]
        mode, size, n = fields[1], fields[6], fields[11]
        p += 110
        need(n and p+n <= len(data) and data[p+n-1] == 0, "name length")
        name = data[p:p+n-1].decode()
        # Stock #37 contains a second entry for the empty dev directory.
        need(name and "\0" not in name, "invalid name")
        if name in items:
            need(stat.S_ISDIR(mode) and size == 0 and items[name][:2] == (mode, 0),
                 "conflicting CPIO entry")
        p = (p+n+3) & ~3
        need(p+size <= len(data), "member bounds")
        if name == "TRAILER!!!":
            need(size == 0 and not any(data[p:]), "unexpected CPIO trailer")
            return items
        items[name] = (mode, size, sha256(data[p:p+size]).hexdigest())
        p = (p+size+3) & ~3


def init_payload(raw):
    need(raw[:8] == b"ANDROID!" and u32(raw, 40) == 4 and u32(raw, 8) == 0
         and u32(raw, 20) == 1584, "init_boot v4 header")
    size = u32(raw, 12)
    need(0 < size <= len(raw)-4096, "ramdisk length")
    return cpio(legacy(raw[4096:4096+size]))


def verify(folder, expected):
    result = {}
    for part, ref in expected.items():
        path = folder / (part + ".img")
        st = path.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_size == ref["bytes"], part + " file or size")
        with path.open("rb") as f:
            h = file_digest(f, "sha256").hexdigest()
        need(h == ref["sha256"], part + " SHA-256")
        record = {"bytes": st.st_size, "sha256": h}
        result[part] = record
        if part in ("init_boot", "boot"):
            with path.open("rb") as f:
                header = f.read(4096)
            need(header[:8] == b"ANDROID!" and u32(header, 40) == 4, part + " v4")
            record.update(header=4, kernel=u32(header, 8), ramdisk=u32(header, 12),
                          empty_cmdline=not any(header[44:1580]))
        if part == "init_boot":
            items = init_payload(path.read_bytes())
            modules = sorted(n for n in items if n.endswith(".ko"))
            need("init" in items and not modules, "stock init")
            record.update(unique_paths=len(items), modules=modules, init_sha256=items["init"][2])
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path)
    cli.add_argument("--all", action="store_true", help="also check vendor_boot, dtbo, vbmeta and DLKM")
    args = cli.parse_args()
    base = Path(__file__).resolve().parents[2] / "r3/preboot/ota.json"
    ota = json.loads(base.read_bytes())["partitions"]
    refs = {n: v for n, v in ota.items() if v["complete"] and (args.all or n in ("boot", "init_boot"))}
    need(len(refs) == (9 if args.all else 2), "OTA inventory")
    print(json.dumps(verify(args.folder, refs), indent=2, sort_keys=True))
