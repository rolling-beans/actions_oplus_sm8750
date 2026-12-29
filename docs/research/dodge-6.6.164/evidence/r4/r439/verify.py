#!/usr/bin/env python3
"""Read-only comparison of four saved files. No device access or execution of image contents.
Usage: python3 -B verify.py reference.img neutral.img after_unpatch.img restored_from_original.img
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

if not __debug__:
    raise RuntimeError('Assertions required')
BOOT = 'a7f3d072ad4fb3cf8f6cdce9fdb9733bc2e307275cacc0d4b8d75fa3c02e3129'
IMAGE = 'ce9b84a562ae3a9e4b92d188eb3ccef77acfdd94ceb8ab9c33f1c205d0693f90'
UNDO = '823fb42f1cca9b482c2820c8f96241facb123fd73582218c90558ec6b3146fac'
IMAGE_UNDO = 'f865bbcededb6141264e21de47b8eba0c6c0489437f9f156c2c014dba78c0ff6'
SIZE = 100663296
END = 4096 + 44763648


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(p, pin):
    assert not p.is_symlink() and p.is_file() and p.stat().st_size == SIZE
    data = p.read_bytes()
    assert len(data) == SIZE and digest(data) == pin
    assert struct.unpack_from('<8sII', data) == (b'ANDROID!', 44763648, 0)
    assert struct.unpack_from('<I', data, 40)[0] == 4
    return data


def main(reference, neutral, after, restored):
    orig = read(reference, BOOT)
    assert orig == read(neutral, BOOT) and orig == read(restored, BOOT)
    other = read(after, UNDO)
    assert orig[:4096] == other[:4096] and orig[END:] == other[END:]
    a, b = orig[4096:END], other[4096:END]
    assert digest(a) == IMAGE and digest(b) == IMAGE_UNDO
    assert a[:64] == b[:64] and a[56:60] == b'ARMd'
    def config(image):
        return zlib.decompress(image[image.index(b'IKCFG_ST')+8:], 31)
    assert config(a) == config(b)
    blocks = 0
    count = 0
    previous = -2
    for start in range(0, len(a), 65536):
        x, y = a[start:start+65536], b[start:start+65536]
        if x == y:
            continue
        for pos, (l, r) in enumerate(zip(x, y), start):
            if l != r:
                blocks += int(previous + 1 != pos)
                previous = pos
                count += 1
    assert (count, blocks) == (16, 8)
    print(json.dumps(dict(neutral_exact=True, original_image_repack_exact=True,
                          unpatch_exact=False, outside_kernel_equal=True, arm64_header_equal=True,
                          ikconfig_equal=True, changed_bytes=count, changed_ranges=blocks)))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
