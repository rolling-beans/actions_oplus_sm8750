"""Assemble the B-only R4.10 test ZIP from two pinned Actions assets and OTA #37.

No private image, private hash, signing key, device I/O or kernel compilation.
"""
import argparse
from base64 import b64decode
import json
from pathlib import Path
import sys
import zipfile

import package48 as ak
from package48 import b, require, sha, E, HERE
sys.path.insert(0, str(E / "r44"))
import fetch37

NAME = "Dodge-6.6.164-354-R4.10-AnyKernel3-B-TEST.zip"
INPUTS = json.loads((HERE / "inputs410.json").read_text())
LOCK = E / "r410/package.json"


def reviewed_image(path):
    asset = json.loads((E / "r42a/ci.json").read_text())["artifacts"]["review"]
    require(asset["id"] == INPUTS["review_artifact"] and
            asset["sha256"] == INPUTS["review_sha256"], "review provenance")
    fetch37.check_file(path, asset["bytes"], asset["sha256"])
    with zipfile.ZipFile(path) as z:
        require(sorted(z.namelist()) == ["Image", "review.json"], "review contents")
        info = json.loads(z.read("review.json"))
        image = z.read("Image")
    require(info["identity"]["run"] == "51773071529" and info["identity"]["attempt"] == "1"
            and info["identity"]["head"] == "3c2df7d7174dca1994181d131b12c29a80a13358"
            and not info["release_allowed"] and not info["boot_allowed"]
            and info["status"] == "REVIEW_REQUIRED", "review identity")
    require(sha(image) == info["image"]["sha256"] == b.av.IMAGE, "Image")
    return image


def restore(image, receipt):
    # Reuse the already verified public AVB envelope. No key generation or resigning.
    raw = b.plain(image) + b64decode(receipt["vbmeta_b64"], validate=True)
    boot = raw.ljust(b.av.SIZE - 64, b"\0") + b64decode(receipt["footer_b64"], validate=True)
    require(len(boot) == b.av.SIZE and sha(boot) == receipt["boot_sha256"] == ak.RECIPE,
            "original R4.8 signed boot")
    require(receipt["signature_verified"] and not receipt["chain_key_matches"]
            and receipt["status"] == "REVIEW_REQUIRED" and not receipt["boot_allowed"]
            and not receipt["boot_tested"] and not receipt["release_allowed"], "AVB scope")
    return boot


def contents(review, template, stock):
    receipt = json.loads(ak.REVIEW.read_text())
    boot = restore(reviewed_image(review), receipt)
    fetch37.check_file(stock, 8388608, b.STOCK_INIT)
    init = stock.read_bytes()
    require(sha(init) == receipt["required_init_boot_sha256"] == b.STOCK_INIT, "OTA #37 init_boot")
    require(INPUTS["template_sha256"] == json.loads(ak.HISTORY.read_text())["archives"]["343"]["actions_sha256"],
            "template provenance")
    files = ak.template(template)
    historical = (HERE / "core48.sh").read_bytes()
    prefix = files[ak.CORE].removesuffix(historical)
    require(sha(prefix) == "8fcc60bed4d6ed33e1d52bd14b21a3cecd5d6262caa872468556101fc22e3266",
            "AK3 prefix")
    files[ak.CORE] = prefix + (HERE / "core410.sh").read_bytes()
    files["boot.img"] = boot
    files["init_boot.img"] = init
    files["boot-public.pem"] = receipt["public_pem"].encode()
    require(sha(files["boot-public.pem"]) == receipt["public_pem_sha256"], "AVB public key")
    files["NOTICE.ru.txt"] = (HERE / "NOTICE410.ru.txt").read_bytes()
    files["anykernel.sh"] = ak.expand("anykernel410.sh.in", BOOT=ak.RECIPE, STOCK=b.STOCK_BOOT,
                                      CLEAN=b.STOCK_INIT, BIND=INPUTS["lkm_binding"])
    files[ak.ENTRY] = ak.expand("update-binary.in", CORE=sha(files[ak.CORE]),
                                SCRIPT=sha(files["anykernel.sh"]), BOOT=ak.RECIPE, CLEAN=b.STOCK_INIT)
    require(not any(b"INIT_LKM=" in v or b"BEGIN PRIVATE KEY" in v for v in files.values()),
            "unexpected private input")
    require(b"conv=excl" not in files[ak.CORE] and
            files[ak.CORE].count(b"conv=nocreat,notrunc,fsync") == 2, "Toybox flags")
    return files


def verify(raw, files):
    meta = ak.verify(raw, files)
    meta.update(name=NAME, stage="R4.10", kernel_run=51773071529,
                members_sha256={k: sha(v) for k, v in sorted(files.items())})
    # The runner can link a different zlib. Require byte identity of the entire ZIP.
    del meta["zlib"]
    return meta


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("review", type=Path)
    cli.add_argument("template", type=Path)
    cli.add_argument("stock", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = cli.parse_args()
    files = contents(args.review, args.template, args.stock)
    raw = args.verify.read_bytes() if args.verify else ak.pack(files)
    report = verify(raw, files)
    require(report == json.loads(LOCK.read_text()), "differs from offline-tested ZIP")
    if args.out:
        require(args.out.name == NAME, "unexpected filename")
        with args.out.open("xb") as target:
            target.write(raw)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
