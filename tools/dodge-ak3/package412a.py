"""Reproduce the locked R4.10 package, then change only its manager contract and version."""
import argparse
import json
from pathlib import Path

import package410 as base
from package410 import ak, E, HERE, require, sha

NAME = "Dodge-6.6.164-354-R4.12a-AnyKernel3-B-TEST.zip"
LOCK = E / "r412a/package.json"
PARENT = json.loads(base.LOCK.read_text())
MANAGER = json.loads((E / "r412/host.json").read_text())["bakasu"]
OLD = b"19945274734af308897f1872f634bb49dc0caf42c450c4b9ec838cad4ce7cb06"


def once(data, key, value):
    require(data.count(key) == 1, "expected one edit site: " + repr(key))
    return data.replace(key, value)


def upgrade(files):
    # The original images and installer must match the published R4.10 exactly.
    require(base.verify(ak.pack(files), files) == PARENT, "base ZIP mismatch")
    out = files.copy()
    guard = (HERE / "manager412a.sh").read_bytes()
    require(MANAGER["ksud_sha256"].encode() in guard and MANAGER["apk_sha256"].encode() in guard
            and MANAGER["code"] == 35354, "manager pins")
    core = files[ak.CORE]
    first = core.index(b"# Never interpret a pending R4.8")
    last = core.index(b"hex410() {", first)
    core = core[:first] + guard + b"\n" + core[last:]
    require(core.count(b"  no_legacy410\n") == 3, "legacy checks")
    core = core.replace(b"  no_legacy410\n", b"  no_legacy412a\n")
    core = once(core, b"  same48 /data/adb/ksud " + OLD, b"  manager412a")
    core = once(core, b"  check_pair410\n  no_legacy412a", b"  check_pair410\n  manager412a\n  no_legacy412a")
    core = once(core, b"permit48=/data/adb/ksu/dodge-354-r410.allow",
                b"permit48=/data/adb/ksu/dodge-354-r412a.allow")
    require(core.count(b"R410 ") == 2, "exit markers")
    out[ak.CORE] = core.replace(b"R410 ", b"R412A ")
    out["anykernel.sh"] = once(files["anykernel.sh"], b"R4.10", b"R4.12a")
    text = once(files["NOTICE.ru.txt"], b"R4.10", b"R4.12a")
    out["NOTICE.ru.txt"] = once(text, b"BakaSU 35351", b"BakaSU 35354 ARM64")
    out[ak.ENTRY] = ak.expand("update-binary.in", CORE=sha(out[ak.CORE]),
                              SCRIPT=sha(out["anykernel.sh"]), BOOT=ak.RECIPE, CLEAN=ak.b.STOCK_INIT)
    require({n for n in files if out[n] != files[n]} ==
            {ak.CORE, ak.ENTRY, "anykernel.sh", "NOTICE.ru.txt"}, "scope")
    return out


def verify(raw, files):
    meta = base.verify(raw, files)
    for name in ("boot", "init_boot"):
        require(sha(files[name + ".img"]) == PARENT[name + "_sha256"], "image drift")
    meta.update(stage="R4.12a", name=NAME, parent_zip_sha256=PARENT["sha256"],
                profile="BakaSU 35354 ARM64, explicit B, known LKM or already pristine OTA init_boot",
                manager_apk_sha256=MANAGER["apk_sha256"], ksud_sha256=MANAGER["ksud_sha256"])
    return meta


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("review", "template", "stock"):
        cli.add_argument(key, type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = cli.parse_args()
    files = upgrade(base.contents(args.review, args.template, args.stock))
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
