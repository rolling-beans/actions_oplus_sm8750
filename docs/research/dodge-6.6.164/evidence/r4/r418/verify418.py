"""Independent offline check of the reviewed R4.18 Android header, AVB signature and payload."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import zipfile

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[5] / ".github/scripts"))
import dodge_boot as b


def check(package, image):
    lock = json.loads((HERE / "package.json").read_bytes())
    env = json.loads((HERE / "envelope.json").read_bytes())
    b.need(b.digest(b.regular(package, lock["bytes"])) == lock["sha256"], "package")
    with zipfile.ZipFile(package) as z:
        b.need(z.namelist() == sorted(lock["members_sha256"]) and
               [name for name in z.namelist() if name.endswith(".img")] == ["boot.img"], "contents")
        for name, pin in lock["members_sha256"].items():
            b.need(b.digest(z.read(name)) == pin, "member " + name)
        raw = z.read("boot.img")
        key = serialization.load_pem_public_key(z.read("boot-public.pem"))
    img = b.regular(image, 44763648)
    b.need(b.digest(img) == lock["image_sha256"] == env["kernel_sha256"], "Image")
    layout = b.payload(raw, img)
    size = layout["avb_original_bytes"]
    v = b.envelope(raw, size)
    b.need(v[:4] == b"AVB0" and struct.unpack_from(">QQI", v, 12) == (576, 1536, 2),
           "AVB header")
    b.need(struct.unpack_from(">QII", v, 112) == (1796083200, 0, 0), "AVB policy")
    auth, aux = v[256:832], v[832:]
    signed = v[:256] + aux
    b.need(key.key_size == 4096 and sha256(signed).digest() == auth[:32] and
           not any(auth[544:]), "authentication data")
    key.verify(auth[32:544], signed, padding.PKCS1v15(), hashes.SHA256())
    key_offset, key_size = struct.unpack_from(">QQ", v, 64)
    pub = aux[key_offset:key_offset+key_size]
    b.need(key_size == 1032 and b.digest(pub) == env["avb_public_key_sha256"] != b.BOOT_KEY and
           key.public_numbers().n == int.from_bytes(pub[8:520], "big"), "test key")
    b.need(struct.unpack_from(">3Q", aux) == (2, 184, size) and aux[132:136] == b"boot" and
           sha256(aux[136:168] + raw[:size]).digest() == aux[168:200], "boot coverage")
    return dict(kernel_sha256=b.digest(img), boot_sha256=b.digest(raw), zip_sha256=b.digest(package.read_bytes()),
                avb_bytes=len(v), signed_by_test_key=True, matches_stock_key=False,
                boot_tested=False, flash_allowed=False, init_boot_in_zip=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("zip", type=Path)
    cli.add_argument("image", type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.zip, args.image), indent=2, sort_keys=True))
