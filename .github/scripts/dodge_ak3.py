#!/usr/bin/env python3
"""Stage an Image-only, repeatable Dodge overlay on the stock pinned AK3 tree."""
from pathlib import Path
import hashlib
import json
import sys

OVERLAY = Path(__file__).resolve().parents[2] / "patches/dodge-6.6.164/anykernel.sh"
ENTRY = "META-INF/com/google/android/update-binary"
CORE = "tools/ak3-core.sh"
PINS = {
    ENTRY: "18bfaca89bdf67115447895e28b65a6127a8ddab6ff2561b214e70cef35f76f9",
    CORE: "0d79197b1ae313bfdb2a60f43ab0865653edec7a81823638a7e8bf430fb6d8d5",
    "anykernel.sh": "adc3358e625ba5175a89027268f9193c7cee84c656e9775b9744b20cc204fcf0",
}


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected regular file {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage(root, evidence):
    report = json.loads((evidence / "linked-report.json").read_text())
    sha = digest(root / "Image")
    if (report["status"] != "PASS_DODGE_164_356" or report["image_sha256"] != sha or
            not report["checks"] or not all(v is True for v in report["checks"].values())):
        raise ValueError("unapproved kernel")
    if any((root / k).exists() for k in (
            "boot.img", "init_boot.img", "zram.zip", "dtb", "vendor_ramdisk", "vendor_patch",
            "zImage", "zImage-dtb", "Image.gz", "Image.sha256")):
        raise ValueError("additional payload")
    if any(digest(root / path) != pin for path, pin in PINS.items()):
        raise ValueError("AK3 input drift")
    entry = root / ENTRY
    anchor = 'export ZIPFILE="$3";\n'
    text = entry.read_text()
    if text.count(anchor) != 1:
        raise ValueError("AK3 slot anchor")
    entry.write_text(text.replace(anchor, anchor + 'export DODGE_REQUESTED_SLOT="$4";\n'))
    (root / "anykernel.sh").write_bytes(OVERLAY.read_bytes())
    (root / "Image.sha256").write_text(sha + "  Image\n")
    manifest = {k: digest(root / k) for k in (*PINS, "Image", "Image.sha256")}
    (evidence / "ak3-files.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Dodge AK3", manifest)


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
