"""Offline review of two redacted Windows reports. No subprocess or device I/O.
Output is never permission to write or boot. Intended before the first change only.
"""
import argparse
import json
from pathlib import Path
import re

FASTBOOT = "e1b1537a9f5e73c746a96f6f2fe3461477320867a4206b7ece138ac1aeef5300"
API = "db92f418f6c384faeebccadbc592fb339af3d51ecfec3ec04bd3572080247bae"
USB = "3ba13420d47c60d958e0d5b333440f9895704879bb7c983b55f195717f621a3e"
STOCK = {
    "boot": (100663296, "d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e"),
    "init_boot": (8388608, "8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07"),
}
EXPECT = {
    "is-userspace": "no", "product": "sun", "unlocked": "yes", "current-slot": "b",
    "slot-count": "2", "snapshot-update-status": "none",
    "slot-successful:b": "yes", "slot-unbootable:b": "no",
    "has-slot:boot": "yes", "has-slot:init_boot": "yes",
    "has-slot:boot_b": "no", "has-slot:init_boot_b": "no",
    "is-logical:boot_b": "no", "is-logical:init_boot_b": "no",
}
SIZES = {"partition-size:" + p + "_b": v[0] for p, v in STOCK.items()}
QUERIES = list(EXPECT) + list(SIZES) + ["max-download-size", "slot-retry-count:b"]


def number(s):
    if isinstance(s, str) and re.fullmatch(r"0[xX][0-9a-fA-F]{1,16}|0|[1-9][0-9]{0,18}", s):
        return int(s, 0)
    return None


def one(report):
    if type(report) is not dict:
        return ["report"]
    errors = []
    for field, value in (("host", "Windows"), ("client", "35.0.2-12147458"),
                         ("device_count", 1), ("client_sha256", FASTBOOT),
                         ("api_sha256", API), ("usb_sha256", USB)):
        if type(report.get(field)) is not type(value) or report[field] != value:
            errors.append(field)
    images = report.get("host_images")
    for name, pair in STOCK.items():
        item = images.get(name) if isinstance(images, dict) else None
        if not (isinstance(item, dict) and type(item.get("bytes")) is int
                and (item["bytes"], item.get("sha256")) == pair):
            errors.append(name + ".img")
    v = report.get("getvar")
    if type(v) is not dict:
        return errors + ["getvar"]
    errors.extend(k for k in EXPECT if v.get(k) != EXPECT[k])
    errors.extend(k for k in SIZES if number(v.get(k)) != SIZES[k])
    limit = number(v.get("max-download-size"))
    if limit is None or not max(SIZES.values()) <= limit <= 0xffffffff:
        errors.append("max-download-size")
    # Successful slots may have zero retries. Do not infer success from the count.
    retries = v.get("slot-retry-count:b")
    if type(retries) is not str or not re.fullmatch("[0-9]{1,3}", retries):
        errors.append("slot-retry-count:b")
    if set(v) - set(QUERIES):
        errors.append("unexpected getvar keys")
    return errors


def review(first, second):
    errors = sorted(set(one(first) + one(second)))
    if first != second:
        errors.append("readings differ")
    return dict(preflight="STOP" if errors else "CONSISTENT_READINGS_ONLY", errors=errors,
                status="REVIEW_REQUIRED", boot_allowed=False, flash_allowed=False, release_allowed=False,
                device_identity_verified=False, readback_verified=False, freshness_verified=False)


def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError("duplicate key")
        result[k] = v
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reports", type=Path, nargs=2)
    args = cli.parse_args()
    verdict = review(*(json.loads(f.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
                       for f in args.reports))
    print(json.dumps(verdict, indent=2))
    raise SystemExit(1 if verdict["errors"] else 0)
