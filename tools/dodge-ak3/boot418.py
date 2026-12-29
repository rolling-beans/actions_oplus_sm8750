"""Sign the one reviewed v4 payload or reconstruct its envelope. Offline only."""
import argparse
from base64 import b64encode, b64decode
import contextlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "docs/research/dodge-6.6.164/evidence/r4"
sys.path.insert(0, str(E / "r47"))
import layout as av

require, sha = av.require, av.sha
STOCK_INIT = "8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07"
STOCK_BOOT = "d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e"
IMAGE = "c2fbbed9c8d3c3d1faa6897dc30fd5a27739467ca9d33f5aed95e86d74fc45ad"
PAYLOAD = "0953f2be443759348ce7a13fbeb0e59ad8fd57197b71926e22a5352af4e6873f"
PROPS = {
    "com.android.build.boot.os_version": "17",
    "com.android.build.boot.fingerprint": "DodgeResearch/dodge/dodge:17/R4.18/356:userdebug/test-keys",
    "com.android.build.boot.security_patch": "2026-09-01",
}


def pinned_tool(tool, w):
    source = av.read(tool, 241989, av.TOOL)
    path = w / "avbtool.py"
    path.write_bytes(source)
    lib = types.ModuleType("avbtool")
    lib.__file__ = str(path)
    exec(compile(source, str(path), "exec"), lib.__dict__)
    return lib


def plain(image):
    require(len(image) == 44763648 and sha(image) == IMAGE, "expected #356 Image")
    page = struct.pack("<8s9I", b"ANDROID!", len(image), 0, 0x220001ac, 1584, 0, 0, 0, 0, 4)
    content = (page.ljust(4096, b"\0") + image).ljust(av.N, b"\0")
    require(sha(content) == PAYLOAD, "R4.18 payload")
    return content


def check(lib, w, boot, public, top, child, init):
    require(len(init) == 8388608 and sha(init) == STOCK_INIT, "clean OTA init_boot only")
    require(sha(top) == av.TOP and sha(child) == av.CHILD, "OTA metadata")
    chain, props = av.references(lib, top, child)
    require(all(PROPS[k] == props[k] for k in PROPS if not k.endswith("fingerprint")), "OS metadata")
    _, descriptors = av.signed(lib, top, 3, 0)
    ih, = [d for d in descriptors if isinstance(d, lib.AvbHashDescriptor) and d.partition_name == "init_boot"]
    require(ih.image_size == 2764800 and ih.hash_algorithm == "sha256"
            and sha(ih.salt + init[:ih.image_size]) == ih.digest.hex(), "OTA init_boot descriptor")
    require(len(boot) == av.SIZE and sha(boot[:av.N]) == PAYLOAD, "changed payload")
    f = lib.AvbFooter(boot[-64:])
    off, length = f.vbmeta_offset, f.vbmeta_size
    require((f.original_image_size, off) == (av.N, av.N) and 2048 <= length <= 4096,
            "AVB footer geometry")
    require(boot[off+length:-64] == bytes(av.SIZE-off-length-64), "extra partition data")
    key, desc = av.signed(lib, boot[off:off+length], 0, av.ROLLBACK)
    require(key != chain.public_key, "separate test authority")
    hd, = [d for d in desc if isinstance(d, lib.AvbHashDescriptor)]
    require(len(desc) == 4 and {d.key: d.value.decode() for d in desc
            if isinstance(d, lib.AvbPropertyDescriptor)} == PROPS, "AVB properties")
    require((hd.partition_name, hd.image_size, hd.hash_algorithm, hd.flags) == ("boot", av.N, "sha256", 0)
            and sha(hd.salt + boot[:av.N]) == hd.digest.hex(), "boot coverage")
    require(public.startswith(b"-----BEGIN PUBLIC KEY-----") and b"PRIVATE" not in public, "public key")
    (w / "public.pem").write_bytes(public)
    (w / "boot.img").write_bytes(boot)
    av.tool(w, "verify_image", "--image", "boot.img", "--key", "public.pem")
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            lib.Avb().verify_image(str(w / "boot.img"), None, None, False, False, expected_key=chain.public_key)
        except lib.AvbError as exc:
            require("does not match key in chained descriptor" in str(exc), "unexpected chain failure")
        else:
            raise ValueError("unexpected ROM key acceptance")
    return dict(boot_bytes=len(boot), boot_sha256=sha(boot), payload_sha256=PAYLOAD,
                kernel_sha256=IMAGE, required_init_boot_sha256=STOCK_INIT,
                chain_key_matches=False, public_pem_sha256=sha(public), avb_public_key_sha256=sha(key),
                signature_verified=True, boot_flags=0, rollback_index=av.ROLLBACK,
                props=PROPS, vbmeta_bytes=length, vbmeta_offset=off, boot_allowed=False,
                boot_tested=False, release_allowed=False, status="REVIEW_REQUIRED")


def sign_once(tool, image, top, child, init):
    content = plain(image)
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        lib = pinned_tool(tool, w)
        (w / "boot.img").write_bytes(content)
        # One-use key, no external signer or persistent private key.
        subprocess.run(["openssl", "genrsa", "-out", "one.pem", "4096"], cwd=w,
                       check=True, timeout=120, capture_output=True)
        public = subprocess.check_output(["openssl", "pkey", "-in", "one.pem", "-pubout"], cwd=w)
        args = [v for k, s in PROPS.items() for v in ("--prop", k + ":" + s)]
        av.tool(w, "add_hash_footer", "--partition_size", str(av.SIZE), "--partition_name", "boot",
                "--algorithm", "SHA256_RSA4096", "--hash_algorithm", "sha256", "--image", "boot.img",
                "--key", "one.pem", "--rollback_index", str(av.ROLLBACK), *args)
        boot = (w / "boot.img").read_bytes()
        meta = check(lib, w, boot, public, top, child, init)
        length = meta["vbmeta_bytes"]
        # Private key and entire image stay in the temporary directory.
        return dict(**meta, flash_allowed=False, public_pem=public.decode(), vbmeta_b64=b64encode(boot[av.N:av.N+length]).decode(),
                    footer_b64=b64encode(boot[-64:]).decode())


def reconstruct(tool, image, top, child, init, receipt):
    raw = plain(image) + b64decode(receipt["vbmeta_b64"], validate=True)
    boot = raw.ljust(av.SIZE - 64, b"\0") + b64decode(receipt["footer_b64"], validate=True)
    require(sha(boot) == receipt["boot_sha256"], "signed envelope digest")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        meta = check(pinned_tool(tool, w), w, boot, receipt["public_pem"].encode(), top, child, init)
    require(all(meta[k] == receipt[k] for k in meta), "receipt consistency")
    return boot


def inputs(cli):
    for name in ("tool", "image", "vbmeta", "child", "init"):
        cli.add_argument(name, type=Path)


def load(args):
    return args.tool, av.read(args.image, 44763648, IMAGE), av.read(args.vbmeta, 12288, av.TOP), \
        av.read(args.child, 2368, av.CHILD), av.read(args.init, 8388608, STOCK_INIT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    inputs(cli)
    cli.add_argument("--new-test-key", type=Path, help="offline only, save new public receipt to an unused path")
    a = cli.parse_args()
    if a.new_test_key:
        with a.new_test_key.open("x") as f:
            print(json.dumps(sign_once(*load(a)), indent=2), file=f)
    else:
        recipe = json.loads((E / "r418/envelope.json").read_text())
        print(sha(reconstruct(*load(a), recipe)))
