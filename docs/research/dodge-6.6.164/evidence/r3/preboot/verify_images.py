#!/usr/bin/env python3
"""Read only pinned, extracted OTA 37 images. Never pass live devices or a running slot."""
import argparse
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

HERE = Path(__file__).resolve().parent
MARKER = b"~Module signature appended~\n"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


def check_avb(name, path, record):
    v = path.read_bytes()
    if not name.startswith("vbmeta"):
        magic, major, _, _, offset, size = struct.unpack_from(">4sIIQQQ", v, len(v) - 64)
        require(magic == b"AVBf" and major == 1, name)
        v = v[offset:offset+size]
    require(v[:4] == b"AVB0" and sha256(v).hexdigest() == record["sha256"], name)
    auth, aux, alg, ho, hs, so, ss, ko, ks = struct.unpack_from(">QQI6Q", v, 12)
    require((alg, hs, ss, ks) == (2, 32, 512, 1032), name)
    a, b = v[256:256+auth], v[256+auth:256+auth+aux]
    signed = v[:256] + b
    key = b[ko:ko+ks]
    require(sha256(key).hexdigest() == record["key_sha256"] and
            sha256(signed).digest() == a[ho:ho+hs], name)
    rsa.RSAPublicNumbers(65537, int.from_bytes(key[8:8+ss], "big")).public_key().verify(
        a[so:so+ss], signed, padding.PKCS1v15(), hashes.SHA256())


def check_cms(blob, folder):
    trailer = len(MARKER) + 12
    fields = struct.unpack_from(">5B3xI", blob, len(blob) - trailer)
    size = fields[-1]
    require(fields[:5] == (0, 0, 2, 0, 0) and 0 < size < len(blob) - trailer, "CMS trailer")
    part, sig, cert = folder / "module", folder / "cms", folder / "public.pem"
    part.write_bytes(blob[:-trailer-size])
    sig.write_bytes(blob[-trailer-size:-trailer])
    when = int(datetime(2026, 12, 25, tzinfo=timezone.utc).timestamp())
    subprocess.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER", "-in", sig,
                    "-content", part, "-nointern", "-certfile", cert, "-CAfile", cert,
                    "-purpose", "any", "-attime", str(when), "-out", "/dev/null"],
                   capture_output=True, check=True)


def check_modules(path, part, index, avb, cms, folder):
    parent = "vbmeta_" + part.removesuffix("_dlkm")
    tree = avb[parent]["trees"][part]
    subprocess.run(["veritysetup", "verify", "--no-superblock", "--format=1",
                    "--data-block-size=4096", "--hash-block-size=4096",
                    "--data-blocks=" + str(tree["size"] // 4096),
                    "--hash-offset=" + str(tree["offset"]), "--hash=sha256",
                    "--salt=" + tree["salt"], path, path, tree["digest"]], check=True)

    def fetch(name):
        return subprocess.check_output(["dump.erofs", "--cat", "--path=/lib/modules/" + name, path])

    for name, info in index["indexes"].items():
        require(sha256(fetch(name)).hexdigest() == info["sha256"], name)
    listing = subprocess.check_output(["dump.erofs", "--ls", "--path=/lib/modules", path], text=True)
    names = [s.split()[-1] for s in listing.splitlines() if s.endswith(".ko")]
    order = "".join(n + "\n" for n in names).encode()
    require(len(names) == index["count"] and sha256(order).hexdigest() == index["order_sha256"], part)
    for name in names:
        blob = fetch(name)
        require(blob.startswith(b"\x7fELF") and blob.endswith(MARKER) == (part == "system_dlkm"), name)
        if part == "system_dlkm":
            require(sha256(blob).hexdigest() == cms["files"][name], name)
            check_cms(blob, folder)
    print(part, len(names), "modules, indexes and verity OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, help="directory of nine complete, original OTA images")
    root = parser.parse_args().images.resolve(strict=True)
    ota, avb, cms = read("ota"), read("avb"), read("cms")
    images = {}
    for name, info in ota["partitions"].items():
        if not info["complete"]:
            continue
        path = root / (name + ".img")
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == info["bytes"],
                name + " requires an unpadded regular file from the OTA")
        with path.open("rb") as f:
            require(file_digest(f, "sha256").hexdigest() == info["sha256"], name + " SHA256")
        images[name] = path
    require(len(images) == 9, "full images")
    for name, record in avb.items():
        check_avb(name, images[name], record)
    with images["boot"].open("rb") as f:
        f.seek(4096 + 34249632)
        der = f.read(1324)
    require(sha256(der).hexdigest() == cms["der"], "stock certificate")
    cert = x509.load_der_x509_certificate(der)
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        (folder / "public.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        for part in ("system_dlkm", "vendor_dlkm"):
            check_modules(images[part], part, ota["dlkm"][part], avb, cms, folder)
    print("9 image hashes, 6 self-consistent AVB signatures, 95 CMS signatures OK")
    print("Device trust, the OTA signer and acceptance by the new kernel are outside this check.")


if __name__ == "__main__":
    main()
