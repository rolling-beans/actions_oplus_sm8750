"""Reproduce the exact R4.18 boot-only ZIP. No private key, network or device I/O."""
import argparse
from base64 import b64decode
import io
import json
from pathlib import Path
import zipfile

import boot418 as boot
import package48 as ak
from package48 import HERE, E, require, sha

NAME = "Dodge-6.6.164-356-R4.18-AnyKernel3-B-TEST.zip"
PRIOR = ak.RECIPE
TARGET = "93792196dd016f0c4a2460a11e92a6848215975418c5d8a21e7e80f900c32a17"
ROOT = E / "r418"
SOURCES = {
    "parent": (18057274719, 20770611, "556d905eb1b708dc4e5dc1312307717bb8eeed2878ff16dfb7e1b1b0a4bf8d5c"),
    "review": (18116639235, 19035269, "3387c35d3ab2be25df6f494a6e045a6c79bb98c9c8a79825556eac7aefa453a8"),
}


def read_zip(path, kind, members):
    _, size, pin = SOURCES[kind]
    raw = boot.av.read(path, size, pin)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(sorted(z.namelist()) == sorted(members), "unexpected ZIP contents")
        return {k: z.read(k) for k in members}


def checked_image(review):
    data = read_zip(review, "review", ["Image", "review.json"])
    require(data["review.json"] == (E / "r417a/review.json").read_bytes(), "review bytes")
    r = json.loads(data["review.json"])
    who = r["identity"]
    require(who["head"] == "ab4e50a59b400cd4bb7dc1f5d001326643eecd57" and
            who["run"] == "52453808860" and who["attempt"] == "1" and r["profile"] == "R4.17"
            and r["status"] == "REVIEW_REQUIRED" and r["zram_writeback_compiled"] is False
            and all(r[k] is False for k in ("release_allowed", "boot_allowed", "boot_tested", "packaged")),
            "review scope")
    require(sha(data["Image"]) == r["image"]["sha256"] == boot.IMAGE, "Image identity")
    return data["Image"]


def restore(image, receipt):
    raw = boot.plain(image) + b64decode(receipt["vbmeta_b64"], validate=True)
    raw = raw.ljust(boot.av.SIZE - 64, b"\0") + b64decode(receipt["footer_b64"], validate=True)
    require(len(raw) == boot.av.SIZE and sha(raw) == receipt["boot_sha256"] == TARGET
            and sha(receipt["public_pem"].encode()) == receipt["public_pem_sha256"]
            and receipt["kernel_sha256"] == boot.IMAGE and receipt["props"] == boot.PROPS
            and receipt["required_init_boot_sha256"] == boot.STOCK_INIT and receipt["signature_verified"]
            and receipt["status"] == "REVIEW_REQUIRED" and all(receipt[k] is False for k in
            ("chain_key_matches", "release_allowed", "boot_allowed", "flash_allowed", "boot_tested")),
            "unexpected AVB receipt or boot")
    return raw


def contents(parent, review):
    prior = json.loads((E / "r412a/package.json").read_text())
    old = read_zip(parent, "parent", prior["members"])
    require({k: sha(v) for k, v in old.items()} == prior["members_sha256"] and
            sha(old["boot.img"]) == PRIOR and sha(old["init_boot.img"]) == boot.STOCK_INIT, "rollback inputs")
    prefix = old[ak.CORE].split(b"# Dodge-specific replacements", 1)[0]
    require(sha(prefix) == "8fcc60bed4d6ed33e1d52bd14b21a3cecd5d6262caa872468556101fc22e3266",
            "AK3 prefix")
    files = {k: old[k] for k in ("LICENSE", ak.STUB)}
    del old
    receipt = json.loads((ROOT / "envelope.json").read_text())
    files["boot.img"] = restore(checked_image(review), receipt)
    files["boot-public.pem"] = receipt["public_pem"].encode()
    files["NOTICE.ru.txt"] = (HERE / "NOTICE418.ru.txt").read_bytes()
    files[ak.CORE] = prefix + (HERE / "core418.sh").read_bytes()
    files["anykernel.sh"] = ak.expand("anykernel418.sh.in", BOOT=TARGET, PRIOR=PRIOR, CLEAN=boot.STOCK_INIT)
    files[ak.ENTRY] = ak.expand("update-binary418.in", CORE=sha(files[ak.CORE]),
                                SCRIPT=sha(files["anykernel.sh"]), BOOT=TARGET)
    audit(files)
    return files


def audit(files):
    require(set(files) == {"boot.img", "boot-public.pem", "NOTICE.ru.txt", "LICENSE",
                           "anykernel.sh", ak.CORE, ak.ENTRY, ak.STUB}, "single image only")
    for data in files.values():
        require(b"PRIVATE KEY-----" not in data, "unexpected private input")
    scripts = b"\n".join(files[k] for k in (ak.ENTRY, "anykernel.sh", ak.CORE))
    require(all(v not in scripts for v in (b"init_boot.img", b"INIT_LKM", b"of=$2", b"boot_a",
                                           b"conv=excl", b"set_active", b"setprop ", b"flash_image ")),
            "unexpected installer feature")
    require([s.strip() for s in scripts.splitlines() if b"of=" in s] == [
        b'dd if="$devboot48" of="$prior418" bs=1048576 conv=nocreat,notrunc,fsync status=none ||',
        b'dd if="$1" of="$devboot48" bs=1048576 conv=nocreat,notrunc,fsync status=none &&'],
        "unexpected dd destination")
    require(scripts.count(b'BLOCK=/dev/block/by-name/boot_b\n') == 1 and
            scripts.count(b'INITBLOCK=/dev/block/by-name/init_boot_b\n') == 1 and
            scripts.count(b'same48 "$devinit48" "$INIT_CLEAN"') >= 2, "target or clean check")
    require(scripts.index(b"exit 20") < scripts.index(b"AUTH_CONSUME") <
            scripts.index(b'transfer418 "$BOOTIMG"'), "authorization order")


def verify(raw, files):
    audit(files)
    # Reuse only AK3's canonical ZIP and byte checks, not its legacy two-image metadata.
    ak.verify(raw, files)
    require(sha(files["boot.img"]) == TARGET, "boot bytes")
    return dict(name=NAME, stage="R4.18", kernel_run=52453808860, bytes=len(raw), sha256=sha(raw),
                members_sha256={k: sha(v) for k, v in sorted(files.items())},
                write_targets=["boot_b"], repair_targets=["boot_b"], prior_boot_sha256=PRIOR,
                required_init_boot_sha256=boot.STOCK_INIT, boot_sha256=TARGET, image_sha256=boot.IMAGE,
                manager_code=35354, default_exit=20, target_tested=False, flash_allowed=False,
                boot_allowed=False, release_allowed=False, status="REVIEW_REQUIRED")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("review", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = cli.parse_args()
    files = contents(args.parent, args.review)
    raw = args.verify.read_bytes() if args.verify else ak.pack(files)
    report = verify(raw, files)
    require(report == json.loads((ROOT / "package.json").read_bytes()), "offline ZIP pin")
    if args.out:
        require(args.out.name == NAME, "unexpected filename")
        with args.out.open("xb") as target:
            target.write(raw)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
