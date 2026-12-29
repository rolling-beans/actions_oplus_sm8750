#!/usr/bin/env python3
"""Read regular files only. Usage: verify.py boot356.img anykernel357.zip [boot357.img]"""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(block):
    return hashlib.sha256(block).hexdigest()


def verify(paths):
    require(len(paths) in (2, 3) and all(f.is_file() and not f.is_symlink() for f in paths),
            "supply ordinary files, not partitions")
    data = json.loads(Path(__file__).with_name("result.json").read_text())
    b = data["boot"]
    old = paths[0].read_bytes()
    require(len(old) == b["size"] and sha(old) == b["old_boot_sha256"], "boot #356")
    require(sha(paths[1].read_bytes()) == data["zip_sha256"], "inner AnyKernel3 ZIP #357")
    with zipfile.ZipFile(paths[1]) as archive:
        for name, digest in data["checked_ak3_files"].items():
            require(archive.namelist().count(name) == 1 and sha(archive.read(name)) == digest, name)
        image = archive.read("Image")
    require(len(image) == b["image_bytes"] and sha(image) == b["image_sha256"], "Image")
    identity = data["identity"]
    pos = identity["notes_offset"]
    notes = image[pos:pos + identity["notes_bytes"]]
    require(sha(notes) == identity["notes_sha256"] and
            notes.endswith(bytes.fromhex("040000001400000003000000474e5500" + identity["gnu_build_id"])),
            "kernel notes")
    require(old[:8] == b"ANDROID!" and struct.unpack_from("<II", old, 8) == (len(image), 0)
            and struct.unpack_from("<I", old, 40) == (4,), "v4")
    start = b["image_offset"]
    end = start + len(image)
    digest = hashlib.sha256(old[:start])
    digest.update(image)
    digest.update(memoryview(old)[end:])
    require(digest.hexdigest() == b["sha256"], "whole readback")
    if len(paths) == 3:
        require(sha(paths[2].read_bytes()) == b["sha256"], "provided readback file")
    covered, offset, n = struct.unpack_from(">QQQ", old, len(old) - 52)
    require(old[-64:-60] == b"AVBf" and (covered, offset, n) ==
            (b["avb_covered_bytes"], b["child_vbmeta_offset"], b["child_vbmeta_bytes"]), "footer")
    meta = old[offset:offset+n]
    require(sha(meta) == b["child_vbmeta_sha256"] and meta[:4] == b"AVB0", "child vbmeta")
    auth = struct.unpack_from(">Q", meta, 12)[0]
    off, size = struct.unpack_from(">QQ", meta, 96)
    entries = meta[256+auth+off:256+auth+off+size]
    hashes = []
    while entries:
        tag, count = struct.unpack_from(">QQ", entries)
        require(16+count <= len(entries), "descriptor size")
        entry, entries = entries[:16+count], entries[16+count:]
        if tag != 2:
            continue
        name_size, salt_size, digest_size = struct.unpack_from(">III", entry, 56)
        require(entry[132:132+name_size] == b"boot" and entry[24:56].rstrip(b"\0") == b"sha256"
                and struct.unpack_from(">Q", entry, 16)[0] == covered, "boot hash metadata")
        p = 132+name_size
        salt = entry[p:p+salt_size]
        expected = entry[p+salt_size:p+salt_size+digest_size].hex()
        require(sha(salt+old[:covered]) == expected == b["boot_descriptor_from_356"], "old descriptor")
        actual = sha(salt+old[:start]+image+old[end:covered])
        require(actual == b["calculated_357"] and actual != expected, "stale descriptor evidence")
        hashes.append(expected)
    require(len(hashes) == 1, "one boot descriptor")
    print("Reproduced #357 readback SHA-256 and stale #356 descriptor. Not a boot approval.")


if __name__ == "__main__":
    verify(list(map(Path, sys.argv[1:])))
