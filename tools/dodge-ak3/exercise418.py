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

from concurrent.futures import ThreadPoolExecutor
from package48 import ENTRY, HERE
from package418 import PRIOR, TARGET, SOURCES, ROOT
from boot418 import STOCK_INIT, require
from exercise48 import digest, write

# Linux standalone AOSP executables built from android-17.0.0_r1.
# Use explicit independently trusted pins for builds with another toolchain.
HOST_SHA256 = {
    "dd": "fb01eb07f92d5ee45fd49ad4d4f33dec705cf2ff6a0a88fdaee3a38bb3bf4731",
    "mktemp": "ac445b03634104d9b8405553a4d4db2adff72dd16f6948a43320505dc386fa12",
    "stat": "97d94e6b1188eee89b0485e5e8adf10583e2ae1fcea142090b41caee838c8086",
    "mksh": "332253891188a2b61ba6fa79cbc962a953219787be0a07fcc3680e9faed22758",
}

# Expected exit, log marker, and ordered partition operations (b = boot, rb = repair boot).
CASES = {
    "check": (20, "CHECK_OK", ""), "clean": (0, "BOOT_READBACK_OK", "b"),
    "no_slot": (1, "EXPLICIT_B", ""), "slot_a": (1, "EXPLICIT_B", ""),
    "recovery": (1, "MANAGER_DIRECTORY", ""), "ota_dir": (1, "POSTINSTALL", ""),
    "permissive": (1, "CONTEXT", ""), "wrong_rom": (1, "ROM", ""),
    "busy": (1, "BUSY", ""), "daemon": (1, "HASH", ""),
    "slot_a_bootconfig": (1, "BOOTCONFIG", ""), "spoofed_b": (1, "HAL 2", ""),
    "wrong_next": (1, "HAL 1", ""), "unbootable": (1, "HAL 6", ""),
    "unsuccessful": (1, "HAL 7", ""), "merging": (1, "HAL 4", ""),
    "hal_error": (1, "HAL 1", ""), "snaps": (1, "SNAPSHOTS", ""),
    "snap_boot": (1, "SNAPSHOT_BOOT", ""), "ota_state": (1, "OTA_STATE", ""),
    "misc": (1, "MISC", ""), "partname": (1, "PARTNAME", ""),
    "size": (1, "SIZE", ""), "readonly": (1, "READ_ONLY", ""),
    "vbmeta": (1, "HASH", ""), "wrong_boot": (1, "HASH", ""),
    "unknown": (1, "HASH", ""), "full": (1, "BACKUP_BOOT", ""),
    "bad_mode": (1, "AUTH_FILE", ""), "stale": (1, "AUTH_BINDING", ""),
    "wrong_zip": (1, "AUTH_BINDING", ""), "bad_source": (1, "AUTH_BINDING", ""),
    "wrong_target": (1, "AUTH_BINDING", ""), "wrong_init": (1, "AUTH_BINDING", ""),
    "stock": (1, "RUNNING_KERNEL", ""), "lkm": (1, "UNEXPECTED_LKM", ""),
    "empty_modules": (1, "UNEXPECTED_LKM", ""), "wrong_notes": (1, "HASH", ""),
    "wrong_btf": (1, "HASH", ""), "late_boot": (1, "HASH", ""),
    "late_init": (1, "HASH", ""), "consumed_init": (1, "HASH", ""),
    "change": (1, "HAL 1", "b"), "refuse": (1, "unchanged", "b"),
    "partial_boot": (1, "PRIOR_BYTES_RESTORED", "b rb"),
    "short_ok": (1, "PRIOR_BYTES_RESTORED", "b rb"),
    "broken_init": (1, "PRIOR_BYTES_RESTORED", "b rb"),
    "both": (1, "REPAIR_FAILED", "b rb"), "repair_swap": (1, "BACKUP_ID", "b"),
    "r412a": (1, "LEGACY_AUTH", ""), "r412a_link": (1, "LEGACY_AUTH", ""),
    "prev_permit": (1, "LEGACY_AUTH", ""),
    "prev_link": (1, "LEGACY_AUTH", ""),
    "old_daemon": (1, "HASH", ""),
    "wrong_version": (1, "APP_VERSION", ""),
    "pm_error": (1, "APP_QUERY", ""),
    "pm_multi": (1, "APP_LAYOUT", ""),
    "apk_modified": (1, "HASH", ""),
    "native_modified": (1, "HASH", ""),
    "native_missing": (1, "FILE", ""),
    "late_manager_change": (1, "APP_VERSION", ""),
    "legacy_auth": (1, "LEGACY_AUTH", ""),
    "legacy_link": (1, "LEGACY_AUTH", ""),
    "auth_link": (1, "AUTH_FILE", ""),
    "temp_fail": (1, "BACKUP_CREATE", ""),
    "collision": (1, "BACKUP_META", ""),
    "wrong_path": (1, "BACKUP_PATH", ""),
    "symlink": (1, "BACKUP_META", ""),
    "hardlink": (1, "BACKUP_META", ""),
    "unsafe_mode": (1, "BACKUP_META", ""),
    "missing_file": (1, "BACKUP_BOOT", ""),
    "short_backup": (1, "BACKUP_META", ""),
    "bad_backup": (1, "BACKUP_HASH", ""),
    "inode": (1, "BACKUP_ID", ""),
}


def trial(base, name, shell, package, pin, entry, init, prior, tools):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = Path(tmp)
        stage = "data/adb/ksu/anykernel3-TEST418"
        for directory in ("system/bin", "dev/block/by-name", stage + "/tmp",
                          "metadata/ota/snapshots", "model-only", "sys/class/block"):
            (root / directory).mkdir(parents=True)
        (root / "data/adb/ksu").chmod(0o700)
        (root / stage).chmod(0o700)
        for app in ("id", "basename", "awk", "tr", "cat", "cut", "tail", "od", "mkdir", "grep", "flock", "unzip",
                    "ls", "timeout", "readlink", "cmp", "printf", "mv"):
            (root / "system/bin" / app).symlink_to((Path("/usr/bin") / app).resolve(strict=True))
        for app in ("pm", "mktemp", "getprop", "uname", "service", "dd", "sha256sum", "stat", "blockdev", "getenforce"):
            dst = root / "system/bin" / app
            shutil.copyfile(HERE / "model-android418.sh", dst)
            dst.chmod(0o755)
        sentinel = root / "data/adb/ksu/sentinel"
        write(sentinel, b"")
        sentinel.chmod(0o600)
        write(root / "model-only/isolated", "test")
        write(root / "data/adb/ksud", "fixture")
        write(root / "data/app/fixture/base.apk", "fixture")
        if name != "native_missing":
            write(root / "data/app/fixture/lib/arm64/libksud.so", "fixture")
        write(root / stage / ENTRY, entry)
        write(root / "proc/modules", "" if name == "empty_modules" else
              ("kernelsu" if name == "lkm" else "sample") + " 0 0 - Live 0\n")
        letter = "a" if name == "slot_a_bootconfig" else "b"
        write(root / "proc/bootconfig", 'androidboot.slot_suffix = "_%s"\n' % letter)
        boot_id = "00000000-0000-0000-0000-000000000410"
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
        write(block / "i", init)
        write(block / "b", prior)
        if name in ("unknown", "wrong_boot"):
            with (block / ("i" if name == "unknown" else "b")).open("r+b") as f:
                f.write(b"?")
        initial = (digest(block / "b"), digest(block / "i"))
        # A permit exists only inside this synthetic namespace.
        permit = root / "data/adb/ksu/dodge-356-r418.allow"
        if name == "r412a":
            write(permit.with_name("dodge-354-r412a.allow"), "old")
        if name == "r412a_link":
            permit.with_name("dodge-354-r412a.allow").symlink_to("missing")
        legacy = permit.with_name("dodge-354.allow")
        previous = permit.with_name("dodge-354-r410.allow")
        if name == "prev_permit":
            write(previous, "old")
        if name == "prev_link":
            previous.symlink_to("missing")
        if name == "legacy_auth":
            write(legacy, "old")
        if name == "legacy_link":
            legacy.symlink_to("missing")
        if name == "auth_link":
            permit.symlink_to("missing")
        elif name not in ("check", "legacy_link"):
            auth = ["DODGE-356-BOOT-B-AND-REPAIR", pin, boot_id, PRIOR, TARGET, STOCK_INIT]
            bad = {"wrong_zip": 1, "stale": 2, "bad_source": 3, "wrong_target": 4, "wrong_init": 5}
            if name in bad:
                auth[bad[name]] = "invalid"
            write(permit, " ".join(auth) + "\n")
            permit.chmod(0o666 if name == "bad_mode" else 0o600)
        permit_present = os.path.lexists(permit)
        env = dict(PATH="/usr/bin", CASE=name, LC_ALL="C",
                   POSTINSTALL="" if name == "recovery" else "/" + stage)
        cmd = ["bwrap", "--unshare-user", "--uid", "0", "--gid", "0", "--die-with-parent", "--cap-drop", "ALL",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
               "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
               "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(package), "/archive.zip"]
        for d in ("system", "data", "proc", "metadata", "sys", "dev/block", "postinstall", "model-only"):
            if (root / d).is_dir():
                cmd += ["--bind", str(root / d), "/" + d]
        cmd += ["--ro-bind", str(block / "i"), "/dev/block/i"]
        for key, path in tools.items():
            dest = "/system/bin/sh" if key == "mksh" else "/model-tools/" + key
            cmd += ["--ro-bind", str(path), dest]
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
        backup_log = root / "model-only/backups"
        backups = backup_log.read_text().split() if backup_log.exists() else []
        require(sentinel.read_bytes() == b"", "link target overwritten")
        trace = root / "model-only/dd-destinations"
        destinations = trace.read_text().split() if trace.exists() else []
        require(all(p == "of=/dev/block/b" or re.fullmatch("of=/" + stage + "/tmp/anykernel/prior-boot[.][a-zA-Z0-9]{6}", p)
                    for p in destinations), "forbidden dd target")
        require(destinations.count("of=/dev/block/b") == len(writes.split()), "unaccounted write")
        require(digest(block / "i") == initial[1], "init_boot changed")
        if name in ("unknown", "wrong_boot", "lkm", "stock", "wrong_notes", "wrong_btf", "r412a", "r412a_link"):
            require(not backups, "late rejection")
        if name in ("late_init", "late_boot", "consumed_init", "late_manager_change") or writes or code == 20:
            require(backups == ["boot"], "backup sequence")
        if code in (0, 20):
            require(("R418 " + reason).encode() in result.stdout, "marker")
            require((b"NO_FLASH" in result.stdout) == (code == 20), "mode")
            backup = root / (root / "model-only/boot").read_text().strip().lstrip("/")
            require(stat.S_IMODE(backup.stat().st_mode) == 0o600 and digest(backup) == PRIOR, "backup")
        consumed = bool(writes) or name == "consumed_init"
        require(os.path.lexists(permit) == (permit_present and not consumed), "permit handling")
        actual = digest(block / "b")
        if name in ("both", "repair_swap"):
            require(actual not in (PRIOR, TARGET), "partial copy expected")
        else:
            require(actual == (TARGET if name in ("clean", "change") else initial[0]), "boot outcome")
        return dict(case=name, exit=code, marker=reason, writes=writes.split(), backups=backups,
                    consumed=consumed, init_unchanged=True)


def exercise(parent, package, pin, shell, cases, tools, pins, jobs):
    require(digest(parent) == SOURCES["parent"][2], "R4.12a ZIP")
    require(pin == json.loads((ROOT / "package.json").read_bytes())["sha256"] == digest(package), "ZIP")
    for key, tool in tools.items():
        require(os.access(tool, os.X_OK) and digest(tool) == pins[key], key + " identity")
    with zipfile.ZipFile(parent) as z:
        prior, init = z.read("boot.img"), z.read("init_boot.img")
    require(sha256(prior).hexdigest() == PRIOR and sha256(init).hexdigest() == STOCK_INIT, "initial pair")
    with zipfile.ZipFile(package) as z:
        entry = z.read(ENTRY)
        require("init_boot.img" not in z.namelist() and sha256(z.read("boot.img")).hexdigest() == TARGET,
                "unexpected images")
    with tempfile.TemporaryDirectory() as work, ThreadPoolExecutor(max_workers=jobs) as pool:
        def run_case(case):
            return trial(work, case, shell, package, pin, entry, init, prior, tools)
        outcomes = list(pool.map(run_case, cases))
    require(digest(package) == pin, "ZIP changed")
    return dict(zip_sha256=pin, simulator="Linux bubblewrap and files", shell=shell,
                real_blocks=False, actual_manager=False, init_read_only=True,
                host_tools_sha256={k: pins[k] for k in tools}, results=outcomes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("package", type=Path)
    cli.add_argument("trusted_sha256")
    cli.add_argument("--shell", choices=["/bin/dash", "/bin/bash", "/system/bin/sh"], default="/system/bin/sh")
    cli.add_argument("--case", action="append", choices=list(CASES))
    cli.add_argument("--jobs", type=int, default=2, choices=range(1, 9))
    for k, pin in HOST_SHA256.items():
        cli.add_argument("--" + k, type=Path, required=k != "mksh", default=os.environ.get("DODGE_HOST_" + k.upper()))
        cli.add_argument("--" + k + "-sha256", default=pin)
    args = cli.parse_args()
    tools = {}
    for key in HOST_SHA256:
        if key == "mksh" and args.shell != "/system/bin/sh":
            continue
        if not getattr(args, key):
            cli.error("set --" + key + " or its DODGE_HOST variable")
        tools[key] = getattr(args, key).absolute()
    pins = {k: getattr(args, k + "_sha256") for k in tools}
    print(json.dumps(exercise(args.parent, args.package.absolute(), args.trusted_sha256, args.shell,
                              args.case or CASES, tools, pins, args.jobs), indent=2))
