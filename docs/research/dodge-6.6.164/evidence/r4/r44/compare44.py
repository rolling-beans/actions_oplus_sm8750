"""Offline comparison of the two published 22 December init_boot files, never write either."""
from hashlib import sha256
import json
from pathlib import Path
import stat
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r41"))
from recovery import cpio, legacy, need, u32

OTA = "8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07"
SF = "979aa8b98fbe0b5dd333ed24277d218289b9727ac639432d537621aca7de0a27"
TOP = "486b2d269d1e0dc64385e83a13fac90e635a079419252a73daef16e5639df06a"


def descriptor(top):
    need(sha256(top).hexdigest() == TOP, "wrong vbmeta")
    auth, aux = unpack_from(">2Q", top, 12)
    start, size = unpack_from(">2Q", top, 96)
    need(0 < size <= start + size <= aux, "descriptor range")
    data = top[256+auth+start:256+auth+start+size]
    hashes = []
    while data:
        tag, n = unpack_from(">2Q", data)
        need(0 < n <= len(data)-16 and n % 8 == 0, "descriptor size")
        item, data = data[:16+n], data[16+n:]
        if tag != 2:
            continue
        length, alg, namesz, s, h, flags = unpack_from(">Q32s4I", item, 16)
        if item[132:132+namesz] == b"init_boot":
            need((length, alg.rstrip(b"\0"), s, h, flags) == (2764800, b"sha256", 32, 32, 0),
                 "descriptor fields")
            hashes.append((length, item[141:173], item[173:205]))
    need(len(hashes) == 1, "unique init_boot descriptor")
    return hashes[0]


def compare(ota, sf, top):
    length, salt, digest = descriptor(top)
    rows, cp, files = {}, [], []
    for name, image, target in (("ota", ota, OTA), ("standalone", sf, SF)):
        need(len(image) == 8388608 and sha256(image).hexdigest() == target, name)
        n = u32(image, 12)
        raw = legacy(image[4096:4096+n])
        items = cpio(raw)
        rows[name] = dict(sha256=target, matches_descriptor=sha256(salt + image[:length]).digest() == digest,
                          ramdisk_bytes=n, cpio_bytes=len(raw), cpio_sha256=sha256(raw).hexdigest(),
                          paths=len(items), init_sha256=items["init"][2],
                          ko_count=sum(k.endswith(".ko") for k in items))
        cp.append(raw)
        files.append(items)
    need(files[0].keys() == files[1].keys() and len(cp[0]) == len(cp[1]), "CPIO layout")
    modes = {}
    for key in sorted(files[0]):
        a, b = (table[key] for table in files)
        need(a[1:] == b[1:], "changed member data " + key)
        if a[0] != b[0]:
            modes[key] = [oct(a[0]), oct(b[0])]
    offsets = [i for i, (x, y) in enumerate(zip(*cp)) if x != y]
    # In newc, c_mode is the 8-byte hex field at offset 14 of each header.
    covered = []
    for key, values in modes.items():
        p = cp[0].index(key.encode() + b"\0") - 110
        for raw, mode in zip(cp, values):
            need(raw[p:p+6] == b"070701" and int(raw[p+14:p+22], 16) == int(mode, 8), "mode field")
        covered.extend(range(p+14, p+22))
    need(set(offsets) <= set(covered), "additional CPIO differences")
    return dict(vbmeta_sha256=TOP, covered=length, images=rows,
                different_bytes=sum(a != b for a, b in zip(ota, sf)), cpio_offsets=offsets,
                modes_ota_then_standalone=modes)


def read(path, size):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_size == size, path.name)
    return path.read_bytes()


if __name__ == "__main__":
    folder, other = map(Path, sys.argv[1:])
    report = compare(read(folder / "init_boot.img", 8388608), read(other, 8388608),
                     read(folder / "vbmeta.img", 12288))
    print(json.dumps(report, indent=2, sort_keys=True))
