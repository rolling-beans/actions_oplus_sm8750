"""Offline inventory for the six Dodge releases. Never extract or run ZIP contents."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

HERE = Path(__file__).resolve().parent
LIMIT = 104857600
MAX_PAYLOAD = 104787968  # R4.3 avbtool add_hash_footer --calc_max_image_size
DEVICE = "68f948ce925318d2eee60fed"


def require(cond, label):
    if not cond:
        raise ValueError(label)


def align(n):
    return ((n + 4095) // 4096) * 4096


def digests(data, record):
    require(len(data) == record["size"], "size")
    # Only for compatibility with the publisher's file inventory.
    md5 = hashlib.md5(data, usedforsecurity=False).hexdigest()
    require(md5 == record["md5"], "catalog MD5")
    return dict(bytes=len(data), md5=md5, sha256=hashlib.sha256(data).hexdigest())


def parse_image(b):
    require(len(b) == LIMIT, "recovery partition size")
    magic, kernel, ramdisk, _, hsize, *reserved, version = struct.unpack_from("<8s9I", b)
    require((magic, version, hsize, reserved) == (b"ANDROID!", 4, 1584, [0]*4), "v4")
    signature, = struct.unpack_from("<I", b, 1580)
    offset = 4096 + align(kernel)
    require(b[offset:offset+4] == bytes.fromhex("02214c18"), "ramdisk LZ4 legacy")
    end = offset + align(ramdisk) + align(signature)
    tag, major, minor, original, vb, size = struct.unpack_from(">4sIIQQQ", b, -64)
    require((tag, major, minor, original, vb) == (b"AVBf", 1, 0, end, end), "AVB footer")
    require(256 <= size <= 65536 and vb + size <= LIMIT - 64 and
            b[vb:vb+4] == b"AVB0", "VBMeta")
    algorithm, = struct.unpack_from(">I", b, vb+28)
    return dict(version=version, kernel_size=kernel, ramdisk_size=ramdisk,
                ramdisk_offset=offset, boot_signature_size=signature, original_size=end,
                vbmeta_algorithm_type=algorithm, vbmeta_size=size)


def audit(directory, row):
    name = "OrangeFox-" + row["version"] + "-dodge.zip"
    require(row["device_id"] == DEVICE and name == row["filename"] and Path(name).name == name,
            "dodge filename")
    path = directory / name
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= LIMIT, "input")
    raw = path.read_bytes()
    receipt = digests(raw, row)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and sum(f.file_size for f in z.infolist()) < 2*LIMIT,
                "members")
        require(z.getinfo("recovery.img").file_size == LIMIT, "recovery.img size")
        require(b'FOX_DEVICE="dodge"' in z.read("META-INF/debug/fox_build_vars.txt").splitlines(),
                "target")
        img = z.read("recovery.img")
        script = z.read("META-INF/com/google/android/update-binary")
    return dict(filename=name, release=row["id"], channel=row["type"], archive=receipt,
                image=digests(img, row["recovery_img"]), header=parse_image(img),
                installer_sha256=hashlib.sha256(script).hexdigest())


def report(directory, catalog):
    rows = json.loads(catalog.read_text())["data"]
    rows = [r for r in rows if r["id"] in IDS]
    require(len(rows) == len(IDS) and {r["id"] for r in rows} == set(IDS), "release set")
    releases = [audit(directory, r) for r in sorted(rows, key=lambda x: IDS.index(x["id"]))]
    h = releases[0]["header"]
    stock = json.loads((HERE.parent / "r41/originals.json").read_text())["boot"]["kernel"]
    test = json.loads((HERE.parent / "r42a/review.json").read_text())["image"]["bytes"]
    models = {}
    for key, n in (("stock37", stock), ("build354", test)):
        payload = 4096 + align(n) + align(h["ramdisk_size"]) + align(h["boot_signature_size"])
        models[key] = dict(kernel=n, payload=payload, margin=MAX_PAYLOAD-payload)
    return dict(catalog="https://api.orangefox.download/v3/releases?codename=dodge",
                device_id=DEVICE, releases=releases, modeled_release=releases[0]["filename"],
                max_payload=MAX_PAYLOAD, models_only=models, bootloader_selection_verified=False,
                device_tested=False, flash_allowed=False, boot_allowed=False, release_allowed=False)


IDS = ("69f791533ba4241a6c1e09af", "69baf46592ddd30a0d733697", "69b6accf92ddd30a0d7335f8",
       "69471d8df46547dde3712328", "6941c477902e7d0208fec4b2", "68fa9c690d705f86f7753ceb")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("catalog", type=Path)
    args = cli.parse_args()
    print(json.dumps(report(args.directory, args.catalog), indent=2))
