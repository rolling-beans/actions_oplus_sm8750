#!/usr/bin/env python3
"""Identify known Dodge partition files by exact bytes. Never open a block device."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import struct

# size, SHA-256, kernel_size, ramdisk_size. Values refer to entire partitions.
REFERENCES = {
    "stock37_boot": (100663296, "d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e", 36608512, 0),
    "stock37_init_boot": (8388608, "8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07", 0, 2756962),
    "boot357": (100663296, "a7f3d072ad4fb3cf8f6cdce9fdb9733bc2e307275cacc0d4b8d75fa3c02e3129", 44763648, 0),
    "boot356": (100663296, "93792196dd016f0c4a2460a11e92a6848215975418c5d8a21e7e80f900c32a17", 44763648, 0),
    "stock37_recovery": (104857600, "1e9d0550213855de37a52aa1be099526b2143bd92cc6a1140392c866cd619d5a", 0, 20581596),
    "fox_R12_0_2": (104857600, "259f43e16d76c522aec2625f014c41e1b9729561e1fa208c6fbecd986ab4364e", 0, 64799651),
}


def check(path, expected):
    size, digest, kernel, ramdisk = REFERENCES[expected]
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size != size:
        raise ValueError("expected a regular file of the reference size")
    with path.open("rb") as f:
        actual = os.fstat(f.fileno())
        if not stat.S_ISREG(actual.st_mode) or not os.path.samestat(before, actual):
            raise ValueError("input changed")
        header = f.read(4096)
        if (len(header) != 4096 or header[:8] != b"ANDROID!" or
                struct.unpack_from("<II", header, 8) != (kernel, ramdisk) or
                struct.unpack_from("<I", header, 40)[0] != 4):
            raise ValueError("unexpected boot header")
        h = hashlib.sha256(header)
        remaining = size - len(header)
        while remaining:
            chunk = f.read(min(remaining, 1024 * 1024))
            if not chunk:
                raise ValueError("short read")
            h.update(chunk)
            remaining -= len(chunk)
        if f.read(1) or h.hexdigest() != digest:
            raise ValueError("file does not match the reference")
    return dict(reference=expected, bytes=size, kernel=kernel, ramdisk=ramdisk,
                sha256=digest, matches=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", choices=sorted(REFERENCES))
    p.add_argument("image", type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(check(args.image, args.reference), sort_keys=True))
    except (OSError, ValueError) as e:
        p.exit(1, f"FAIL {type(e).__name__}\n")
