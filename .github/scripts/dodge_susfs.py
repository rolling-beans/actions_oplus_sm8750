#!/usr/bin/env python3
"""Replay the three reviewed ACK .164 context changes for the external patch."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys

REVISION = "94986ea8c162e4ca55ca4be5f4853446cf66e257"
SOURCE = "7da4d1a8b994fde307e9c54ed22edb44164e11bdb7e044a5b2208db06b4ecbcd"
ADAPTED = "f6e3abdab5987d0de22f7d34088b678d9daf12a9c58a239503aaf03a355cefce"
BEFORE = {
    "security/selinux/selinuxfs.c": "6d914668b8fb254ffa9da5f77071b4019a1764ea443f75458dbc3f6786c19335",
    "fs/namespace.c": "dd3074ccac001a65fa822f0fb94ce24d267543dba48637c325849667fba1306f",
    "fs/stat.c": "8d840e90bea0992c0199c8ab10c20de1ced448a35be697e13f4b6a970b9480ca",
}
AFTER = {
    "security/selinux/selinuxfs.c": "406632e9ca45d0287e5fbd22aee2b8d6f22aaadbe1b044cf0ced41892ff7da87",
    "fs/namespace.c": "64a65edf3b3e604e8751d14f3d887e49683acc30ac9d0b54498cd988d46e3bc9",
    "fs/stat.c": "40b6a99657a7ec8c634d56d407699648b05f14eb250ef23f31a0b57b948dbb3f",
}
# GNU patch with LC_ALL=C. Includes all 28 filenames and 54 exact offsets.
LOGS = {
    "dry-run": "b19fd3d8a5f5ef32eba3a9f4906746ee0ab462070a3565370ee6050c3b73015f",
    "apply": "80db27e2bba378d01fbf28df4b6450e5503e7cf5e81e790e842f69429a9bc377",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(got, expected, label):
    if got != expected:
        raise ValueError(f"{label} mismatch: {got} (expected {expected})")


def payload(data):
    return [line for line in data.splitlines(True) if line.startswith((b"+", b"-"))]


def adapt(raw):
    check(sha(raw), SOURCE, "SUSFS input")
    # Use original 1-based line numbers. No insertion changes the list indices.
    lines = raw.splitlines(True)
    # fs/namespace.c #8, clone_mnt
    lines[910 - 1] = lines[910 - 1].replace(b"MNT_INTERNAL)", b"MNT_INTERNAL|MNT_UMOUNT)")
    # fs/stat.c #2, vfs_getattr_nosec. Extend both sides for patch -F0.
    lines[2022 - 1] = lines[2022 - 1].replace(b"-131,10 +146,53", b"-134,12 +149,55")
    lines[2023 - 1] = b" \t\t\t\t  STATX_ATTR_DAX |\n \t\t\t\t  STATX_ATTR_VERITY);\n"
    lines[2075 - 1] += b" }\n"
    # fs/stat.c #5, vfs_statx
    lines[2106 - 1] = lines[2106 - 1].replace(b"-247,7 +321,16", b"-251,11 +325,20")
    lines[2108 - 1] += b" \tif (error)\n \t\tgoto out_path;\n"
    lines[2122 - 1] += (b" \t\tstat->attributes |= STATX_ATTR_MOUNT_ROOT;\n"
                       b" \tstat->attributes_mask |= STATX_ATTR_MOUNT_ROOT;\n")
    data = b"".join(lines)
    if payload(data) != payload(raw):
        raise ValueError("Added or removed lines changed")
    check(sha(data), ADAPTED, "SUSFS adapted patch")
    return data


def verify_vfs(root, expected):
    for name, digest in expected.items():
        check(sha((root / name).read_bytes()), digest, name)


def apply(root, patch, evidence, revision):
    check(revision, os.environ.get("SUSFS_SHA", REVISION), "SUSFS revision")
    data = adapt(patch.read_bytes())
    verify_vfs(root, BEFORE)
    print(f"SUSFS {revision} source={SOURCE} adapted={ADAPTED}", flush=True)
    for stage, option in (("dry-run", "--dry-run"), ("apply", "--no-backup-if-mismatch")):
        result = sp.run(["patch", "--batch", "-p1", "--forward", "-F0", option],
                        cwd=root, env={**os.environ, "LC_ALL": "C"}, input=data,
                        stdout=sp.PIPE, stderr=sp.STDOUT)
        (evidence / f"susfs-{stage}.txt").write_bytes(result.stdout)
        sys.stdout.buffer.write(result.stdout)
        sys.stdout.buffer.flush()
        result.check_returncode()
        check(sha(result.stdout), LOGS[stage], f"SUSFS {stage} transcript")
    verify_vfs(root, AFTER)
    sp.run(["git", "apply", "-p1", "--reverse", "--check", "-"], cwd=root,
           input=data, check=True)
    receipt = {"revision": revision, "source_sha256": SOURCE, "adapted_sha256": sha(data),
               "payload_identical": True, "before": BEFORE, "after": AFTER,
               "log_sha256": LOGS, "reverse_checked": True}
    (evidence / "susfs-context.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    apply(Path.cwd(), Path(sys.argv[1]), Path(sys.argv[2]),
          sp.check_output(["git", "-C", "../susfs4ksu", "rev-parse", "HEAD"], text=True).strip())
