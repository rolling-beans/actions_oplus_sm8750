"""Execute a pinned package under bubblewrap with fake Android services, ordinary files only."""
from hashlib import sha256
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

from package48 import ENTRY, RECIPE, HERE
from boot48 import STOCK_BOOT, STOCK_INIT, require

# name -> process exit, last marker, ordered block writes. r means one repair.
CASES = {
    "busy": (1, "BUSY", ""),
    "check": (20, "CHECK_OK", ""), "clean_check": (20, "CHECK_OK", ""),
    "no_slot": (1, "EXPLICIT_B", ""), "slot_a": (1, "EXPLICIT_B", ""),
    "recovery": (1, "MANAGER_DIRECTORY", ""), "ota_dir": (1, "POSTINSTALL", ""),
    "permissive": (1, "CONTEXT", ""), "wrong_rom": (1, "ROM", ""),
    "no_lkm": (1, "EXPECTED_RUNNING_LKM", ""), "daemon": (1, "HASH", ""),
    "slot_a_bootconfig": (1, "BOOTCONFIG", ""), "spoofed_b": (1, "HAL 2", ""),
    "wrong_next": (1, "HAL 1", ""), "unbootable": (1, "HAL 6", ""),
    "unsuccessful": (1, "HAL 7", ""), "merging": (1, "HAL 4", ""),
    "hal_error": (1, "HAL 1", ""), "snaps": (1, "SNAPSHOTS", ""),
    "snap_boot": (1, "SNAPSHOT_BOOT", ""), "ota_state": (1, "OTA_STATE", ""),
    "misc": (1, "MISC", ""), "partname": (1, "PARTNAME", ""),
    "size": (1, "SIZE", ""), "readonly": (1, "READ_ONLY", ""),
    "vbmeta": (1, "HASH", ""), "wrong_boot": (1, "HASH", ""),
    "unknown": (1, "UNKNOWN_INIT", ""), "full": (1, "BACKUP_BOOT", ""),
    "bad_mode": (1, "AUTH_FILE", ""), "stale": (1, "AUTH_BINDING", ""),
    "wrong_zip": (1, "AUTH_BINDING", ""), "bad_source": (1, "AUTH_BINDING", ""),
    "pair": (0, "PAIR_READBACK_OK", "i b"), "clean": (0, "PAIR_READBACK_OK", "b"),
    "change": (1, "HAL 1", "i"), "refuse": (1, "unchanged", "i"),
    "partial_init": (1, "PRIOR_BYTES_RESTORED", "i ri"),
    "partial_boot": (1, "PRIOR_BYTES_RESTORED", "i b rb"),
    "short_ok": (1, "PRIOR_BYTES_RESTORED", "i b rb"),
    "broken_init": (1, "PRIOR_BYTES_RESTORED", "i b rb"),
    "both": (1, "REPAIR_FAILED", "i b rb"),
}


def digest(path):
    h = sha256()
    require(stat.S_ISREG(path.lstat().st_mode), "ordinary file required")
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data.encode() if isinstance(data, str) else data)


def trial(base, name, shell, package, pin, entry, init, lkm, old_b, old_i):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = Path(tmp)
        stage = "data/adb/ksu/anykernel3-TEST48"
        for directory in ("system/bin", "dev/block/by-name", stage + "/tmp",
                          "metadata/ota/snapshots", "model-only", "sys/class/block"):
            (root / directory).mkdir(parents=True)
        for app in ("basename", "awk", "tr", "cat", "cut", "tail", "od", "mkdir", "grep", "flock", "unzip",
                    "ls", "timeout", "readlink", "cmp", "printf", "mv"):
            (root / "system/bin" / app).symlink_to((Path("/usr/bin") / app).resolve(strict=True))
        for app in ("id", "getprop", "uname", "service", "dd", "sha256sum", "stat", "blockdev", "getenforce"):
            dst = root / "system/bin" / app
            shutil.copyfile(HERE / "model-android.sh", dst)
            dst.chmod(0o755)
        write(root / "model-only/isolated", "test")
        write(root / "data/adb/ksud", "fixture")
        write(root / stage / ENTRY, entry)
        write(root / "proc/modules", "" if name == "no_lkm" else "kernelsu 0 0 - Live 0\n")
        letter = "a" if name == "slot_a_bootconfig" else "b"
        write(root / "proc/bootconfig", 'androidboot.slot_suffix = "_%s"\n' % letter)
        boot_id = "00000000-0000-0000-0000-000000000048"
        write(root / "proc/sys/kernel/random/boot_id", boot_id + "\n")
        write(root / "metadata/ota/state", "busy" if name == "ota_state" else "")
        if name == "snaps":
            write(root / "metadata/ota/snapshots/existing", "pending")
        if name == "snap_boot":
            write(root / "metadata/ota/snapshot-boot", "pending")
        if name == "ota_dir":
            (root / "postinstall/tmp").mkdir(parents=True)
        block = root / "dev/block"
        write(block / "by-name/misc", bytes(32768) + bytes.fromhex("02b00a74560001" if name != "misc"
                                                                   else "02b00a74560101"))
        for k, p, minor in (("b", "boot_b", 34), ("i", "init_boot_b", 51)):
            target = "boot_a" if name == "partname" and k == "b" else p
            write(root / "sys/class/block" / k / "uevent",
                  "MAJOR=259\nMINOR=%d\nPARTNAME=%s\n" % (minor, target))
            (block / "by-name" / p).symlink_to("../" + k)
        clean = name in ("clean", "clean_check")
        for path, size, content in ((block / "i", 8388608, init if clean else b"LKM fixture"),
                                    (block / "b", 100663296, b"boot fixture")):
            write(path, content)
            with path.open("ab") as f:
                f.truncate(size)
        for bad, node in (("unknown", "i"), ("wrong_boot", "b")):
            if name == bad:
                with (block / node).open("r+b") as f:
                    f.write(b"?")
        initial = STOCK_INIT if clean else lkm
        before = (digest(block / "b"), digest(block / "i"))
        # The synthetic ID never refers to a real device. Only in this namespace.
        if name not in ("check", "clean_check"):
            auth = ["DODGE-354-B-PAIR-AND-REPAIR", pin, boot_id, initial]
            if name in ("wrong_zip", "stale", "bad_source"):
                auth[{"wrong_zip": 1, "stale": 2, "bad_source": 3}[name]] = "invalid"
            write(root / "data/adb/ksu/dodge-354.allow", " ".join(auth) + "\n")
        env = dict(PATH="/usr/bin", CASE=name, MODEL_BOOT=old_b, MODEL_LKM=old_i,
                   STOCK_BOOT=STOCK_BOOT, STOCK_LKM=lkm, LC_ALL="C",
                   POSTINSTALL="" if name == "recovery" else "/" + stage)
        cmd = ["bwrap", "--unshare-user", "--die-with-parent", "--cap-drop", "ALL",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
               "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
               "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(package), "/archive.zip"]
        for d in ("system", "data", "proc", "metadata", "sys", "dev/block", "postinstall", "model-only"):
            if (root / d).is_dir():
                cmd += ["--bind", str(root / d), "/" + d]
        if shell == "/system/bin/sh":
            ksh = Path(os.environ["DODGE_HOST_MKSH"]).absolute()
            require(digest(ksh) == "332253891188a2b61ba6fa79cbc962a953219787be0a07fcc3680e9faed22758", "host mksh identity")
            cmd += ["--ro-bind", str(ksh), shell]
        cmd += ["--chdir", "/" + stage, shell, ENTRY, "3", "1", "/archive.zip"]
        if name != "no_slot":
            cmd.append("a" if name == "slot_a" else "b")
        with (root / "data/adb/ksud").open("rb") as competing:
            if name == "busy":
                fcntl.flock(competing, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = subprocess.run(cmd, capture_output=True, timeout=90, env=env)
        log = root / "model-only/log"
        writes = " ".join(log.read_text().split()) if log.exists() else ""
        code, reason, wanted = CASES[name]
        if (result.returncode, writes) != (code, wanted) or reason.encode() not in result.stdout:
            raise ValueError((name, result.returncode, writes, result.stdout[-360:], result.stderr[-460:]))
        calls = root / "model-only/getters"
        if calls.exists():
            require(set(calls.read_text().split()) <= set("123467"), "non-getter")
        if not writes:
            require((digest(block / "b"), digest(block / "i")) == before, "unexpected file change")
        else:
            require(not (root / "data/adb/ksu/dodge-354.allow").exists(), "approval not consumed")
            b, i = digest(block / "b"), digest(block / "i")
            if name == "both":
                require(b not in (RECIPE, old_b), "double failure was not simulated")
            else:
                require(b == (RECIPE if code == 0 else old_b), "boot outcome")
            if name != "broken_init":
                require(i == (old_i if name in ("refuse", "partial_init") else STOCK_INIT), "init outcome")
            else:
                require(i != STOCK_INIT, "concurrent change not simulated")
        return {"case": name, "exit": code, "marker": reason, "writes": writes.split()}


def exercise(package, pin, shell, cases):
    require(pin == "529244e31b7a61a541526d4c46121cbdd3dac1de93fbcc89db8bdb7e5be1d4c6"
            and digest(package) == pin, "unexpected ZIP")
    with zipfile.ZipFile(package) as z:
        entry, init = z.read(ENTRY), z.read("init_boot.img")
        lkm = re.search(rb"(?m)^INIT_LKM=([0-9a-f]{64})$", z.read("anykernel.sh"))[1].decode()
        require(sha256(init).hexdigest() == STOCK_INIT and sha256(z.read("boot.img")).hexdigest() == RECIPE,
                "unexpected images")
    old_b = sha256(b"boot fixture".ljust(100663296, b"\0")).hexdigest()
    old_i = sha256(b"LKM fixture".ljust(8388608, b"\0")).hexdigest()
    with tempfile.TemporaryDirectory() as work:
        outcomes = [trial(work, k, shell, package, pin, entry, init, lkm, old_b, old_i) for k in cases]
    return dict(zip_sha256=pin, simulator="Linux bubblewrap and files", shell=shell,
                real_blocks=False, actual_manager=False, results=outcomes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("package", type=Path)
    cli.add_argument("trusted_sha256")
    cli.add_argument("--shell", choices=["/bin/dash", "/bin/bash", "/system/bin/sh"], default="/bin/dash")
    cli.add_argument("--case", action="append", choices=list(CASES))
    opt = cli.parse_args()
    print(json.dumps(exercise(opt.package.absolute(), opt.trusted_sha256, opt.shell, opt.case or CASES), indent=2))
