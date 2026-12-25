"""Verify the three extracted #37 inputs and round-trip both original Android v4 payloads."""
from hashlib import file_digest
import json
import shutil
import stat
from pathlib import Path
import struct
import sys
import tempfile

import aosp
from aosp import HERE, read, require, sha

PRE = HERE.parents[1] / "r3/preboot"
sys.path[:0] = [str(HERE.parents[5] / ".github/scripts"), str(PRE)]
import dodge_boot as boot
sys.path.insert(0, str(HERE.parent / "r41"))
import recovery
import verify_images


def binding(top, init):
    auth, aux = struct.unpack_from(">QQ", top, 12)
    start, size, rollback, flags = struct.unpack_from(">QQQI", top, 96)
    require(0 < size <= start+size <= aux and (flags, rollback) == (3, 0), "original vbmeta")
    data = top[256+auth+start:256+auth+start+size]
    chain, hashes = [], []
    while data:
        tag, n = struct.unpack_from(">QQ", data)
        require(n > 0 and n % 8 == 0 and 16+n <= len(data), "AVB descriptor size")
        item, data = data[:16+n], data[16+n:]
        if tag == 4:
            location, namesz, keysize, cflags = struct.unpack_from(">4I", item, 16)
            if item[92:92+namesz] == b"boot":
                key = item[92+namesz:92+namesz+keysize]
                require((location, keysize, cflags, sha(key)) == (4, 1032, 0, boot.BOOT_KEY),
                        "boot chain descriptor")
                chain.append(location)
        if tag == 2:
            length, alg, namesz, s, h, hflags = struct.unpack_from(">Q32s4I", item, 16)
            if item[132:132+namesz] == b"init_boot":
                require((length, alg.rstrip(b"\0"), s, h, hflags) == (2764800, b"sha256", 32, 32, 0),
                        "init_boot descriptor")
                offset = 132+namesz
                expected = item[offset+s:offset+s+h].hex()
                require(sha(item[offset:offset+s]+init[:length]) == expected, "init_boot content")
                hashes.append(length)
    require(chain == [4] and hashes == [2764800], "missing or duplicate child")
    return dict(vbmeta_sha256=sha(top), original_flags=flags, boot_chain_location=chain[0],
                boot_key_sha256=boot.BOOT_KEY, init_boot_hash_verified_bytes=hashes[0],
                top_signature_verified=True, device_trust=None)


def stock(folder, tools):
    inventory = read(HERE.parent / "r41/originals.json")
    require(sha(inventory) == boot.ORIGINALS, "R4.1 inventory")
    items = json.loads(inventory)
    pair = recovery.verify(folder, {n: items[n] for n in ("boot", "init_boot", "vbmeta")})
    refs = json.loads((PRE / "avb.json").read_bytes())
    verify_images.check_avb("vbmeta", folder / "vbmeta.img", refs["vbmeta"])
    top = read(folder / "vbmeta.img", 12288)
    init = read(folder / "init_boot.img", 8388608)
    require(sha(top) == refs["vbmeta"]["sha256"] and sha(init) == pair["init_boot"]["sha256"],
            "unchanged inputs")
    root = binding(top, init)
    del init
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        aosp.prepare(work, tools, avb=True)
        for name, end in [("boot", 36614144), ("init_boot", 2764800)]:
            path, copy = folder / (name+".img"), work / (name+".img")
            require(stat.S_ISREG(path.lstat().st_mode), "ordinary file required")
            with path.open("rb") as src, copy.open("xb") as dst:
                shutil.copyfileobj(src, dst, 512 * 1024)
            with copy.open("rb") as src:
                require(file_digest(src, "sha256").hexdigest() == pair[name]["sha256"], "input changed")
                src.seek(-64, 2)
                magic, major, minor, length, off, size = struct.unpack(">4sIIQQQ28x", src.read(64))
                require((magic, major, minor, length, off) == (b"AVBf", 1, 0, end, end)
                        and size == (2368 if name == "boot" else 832), "envelope")
                src.seek(off)
                vbmeta = src.read(size)
            if name == "boot":
                require(sha(vbmeta) == boot.STOCK_VBMETA and sha(vbmeta[1328:2360]) == boot.BOOT_KEY,
                        "boot child signature input or key")
            rt = aosp.roundtrip(work, name, end)
            result[name] = dict(rt, partition_sha256=pair[name]["sha256"], partition_bytes=pair[name]["bytes"],
                                vbmeta_bytes=size, vbmeta_sha256=sha(vbmeta))
        version = aosp.run(work, "avbtool.py", ["version"]).decode().strip()
        require(version == "avbtool 1.4.0", "version")
        out = aosp.run(work, "avbtool.py", ["verify_image", "--image", "boot.img"]).decode()
        require("SHA256_RSA4096" in out and "36614144" in out, "verify_image output " + out[:240])
        for name, row in result.items():
            with (work / (name+".img")).open("rb") as f:
                require(file_digest(f, "sha256").hexdigest() == row["partition_sha256"], "modified copy")
    return dict(pair=result, binding=root, avbtool=version,
                avbtool_stock_boot_verified=True, init_boot_ko=pair["init_boot"]["modules"],
                init_boot_paths=pair["init_boot"]["unique_paths"],
                boot_allowed=False, boot_tested=False, release_allowed=False)


if __name__ == "__main__":
    require(len(sys.argv) == 3, "use stock43.py DIR_WITH_THREE_STOCK_IMAGES DIR_WITH_TOOLS")
    print(json.dumps(stock(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
