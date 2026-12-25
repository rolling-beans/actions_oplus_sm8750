"""R4.9 host differential: original check, changing only the backing dd in bwrap.

Requires the owner's pinned R4.8 ZIP and DODGE_HOST_MKSH, as in R4.8.
Use locally built Linux executables from the recorded AOSP source. No devices.
"""
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os
import stat
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "tools/dodge-ak3"))
import exercise48 as r48

PIN = "529244e31b7a61a541526d4c46121cbdd3dac1de93fbcc89db8bdb7e5be1d4c6"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def run_zip(package, toy_dd=None):
    observed = {}

    def intercept(cmd, **kwargs):
        check(cmd[0] == "bwrap" and kwargs["env"]["CASE"] == "check", "unexpected invocation")
        check(cmd[-4:] == ["3", "1", "/archive.zip", "b"], "installer arguments")
        blocks = Path(cmd[cmd.index("/dev/block") - 1])
        files = [blocks / name for name in ("b", "i")]
        check(blocks.parts[-2:] == ("dev", "block"), "fixture layout")
        root = blocks.parents[1]
        stage = root / cmd[cmd.index("--chdir") + 1].lstrip("/")
        check((root / "model-only/isolated").is_file(), "isolation marker")
        check(not (root / "data/adb/ksu/dodge-354.allow").exists(), "unexpected permit")
        before = [r48.digest(p) for p in files]
        if toy_dd:
            i = cmd.index("--chdir")
            cmd = cmd[:i] + ["--ro-bind", str(toy_dd), "/usr/bin/dd"] + cmd[i:]
        proc = subprocess.run(cmd, **kwargs)
        check([r48.digest(p) for p in files] == before, "fixture changed")
        check(not (root / "model-only/log").exists(), "unexpected transfer")
        backups = [p for p in ("prior-boot", "prior-init")
                   if (stage / "tmp/anykernel" / p).is_file()]
        check(backups == ([] if toy_dd else ["prior-boot", "prior-init"]), "backup files")
        check(b"B: known LKM on disk." in proc.stdout and
              b"B: stock boot, OTA clear, package hashes OK." in proc.stdout, "setup")
        if toy_dd:
            check(proc.returncode == 1 and proc.stderr.strip() == b"dd: bad conv=excl"
                  and proc.stdout.splitlines()[-1] == b"ui_print STOP BACKUP_BOOT"
                  and b"CHECK_OK" not in proc.stdout, "unexpected Toybox outcome")
        else:
            check(proc.returncode == 20 and b"CHECK_OK | NO_FLASH" in proc.stdout, "control")
        observed.update(exit=proc.returncode, marker="STOP BACKUP_BOOT" if toy_dd else "CHECK_OK",
                        backups=backups, stderr=proc.stderr.decode().strip(),
                        fixture_writes=[], both_fixture_digests_unchanged=True)
        return proc

    # Keep R4.8's original expectations. Record the precise failure of that control.
    with patch.object(r48, "subprocess", types.SimpleNamespace(run=intercept)):
        try:
            r48.exercise(package, PIN, "/system/bin/sh", ["check"])
        except ValueError as exc:
            detail = exc.args[0]
            if not (toy_dd and observed and isinstance(detail, tuple)
                    and detail[:3] == ("check", 1, "") and b"STOP BACKUP_BOOT" in detail[3]
                    and detail[4].strip() == b"dd: bad conv=excl"):
                raise
        else:
            check(bool(observed) and not toy_dd, "missing expected R4.8 failure")
    return observed


def file_probe(dd, mktemp):
    # Separate candidate primitive using only synthetic regular files. No ZIP changes.
    results = []
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        check(stat.S_IMODE(d.stat().st_mode) == 0o700, "directory mode")
        for size in (96 << 20, 8 << 20):
            src = d / ("input-" + str(size))
            with src.open("xb") as f:
                for i in range(size >> 20):
                    f.write(bytes([i + 1]) * 1048576)
            name = subprocess.check_output([mktemp, str(d / "prior.XXXXXX")], text=True).strip()
            dst = Path(name)
            check(dst.parent == d and dst.name.startswith("prior."), "new path")
            st = dst.lstat()
            check(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and
                  st.st_nlink == 1 and st.st_size == 0 and st.st_uid == os.getuid(), "mktemp")
            args = ["bs=1048576", "conv=nocreat,notrunc,fsync", "status=none"]
            subprocess.run([dd, f"if={src}", f"of={dst}", *args], check=True)
            out = dst.lstat()
            check((st.st_dev, st.st_ino) == (out.st_dev, out.st_ino) and out.st_nlink == 1 and
                  out.st_size == size and r48.digest(src) == r48.digest(dst), "copy mismatch")
            missing = d / "absent"
            p = subprocess.run([dd, f"if={src}", f"of={missing}", *args], capture_output=True)
            check(p.returncode != 0 and not os.path.lexists(missing), "nocreat")
            results.append(dict(bytes=size, same_inode=True, sha256_match=True, missing_refused=True))
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("zip48", type=Path)
    cli.add_argument("dd", type=Path)
    cli.add_argument("mktemp", type=Path)
    opts = cli.parse_args()
    package, dd, mktemp = (p.resolve(strict=True) for p in (opts.zip48, opts.dd, opts.mktemp))
    check(sys.platform == "linux" and os.uname().machine == "x86_64", "Linux host only")
    for p in (dd, mktemp):
        check(stat.S_ISREG(p.stat().st_mode) and os.access(p, os.X_OK), "host binary")
    report = dict(zip_sha256=PIN, real_blocks=False, actual_manager=False,
                  host_dd_sha256=r48.digest(dd), host_mktemp_sha256=r48.digest(mktemp),
                  control=run_zip(package), toybox=run_zip(package, dd),
                  separate_regular_file_probe=file_probe(dd, mktemp))
    print(json.dumps(report, indent=2))
