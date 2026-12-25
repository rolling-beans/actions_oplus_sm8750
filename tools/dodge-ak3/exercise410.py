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
from package48 import ENTRY, RECIPE, HERE
from boot48 import STOCK_BOOT, STOCK_INIT, require
from exercise48 import CASES as R48_CASES, digest, write

# Linux standalone AOSP executables built from android-17.0.0_r1.
# Use explicit independently trusted pins for builds with another toolchain.
HOST_SHA256 = {
    "dd": "3e06b1d53515cc95aacb7ca1b838739e401d5c4516ccd1f6fe93a3de792922a0",
    "mktemp": "edb83c6d7444589457095dcef3819b6948f31cf173cb093e7481cae2cbefa230",
    "stat": "98e3e8cca0ff14c18122539b1b8d0f0115a8621c1f1445cd8badbf5f9571868b",
    "mksh": "332253891188a2b61ba6fa79cbc962a953219787be0a07fcc3680e9faed22758",
}

# Existing sequence notation: i = init, b = boot, ri/rb = repair.
CASES = {
    **R48_CASES,
    "legacy_auth": (1, "LEGACY_AUTH", ""),
    "legacy_link": (1, "LEGACY_AUTH", ""),
    "auth_link": (1, "AUTH_FILE", ""),
    "bind_error": (1, "INIT_BIND", ""),
    "bind_mismatch": (1, "UNKNOWN_INIT", ""),
    "temp_fail": (1, "BACKUP_CREATE", ""),
    "collision": (1, "BACKUP_META", ""),
    "wrong_path": (1, "BACKUP_PATH", ""),
    "symlink": (1, "BACKUP_META", ""),
    "hardlink": (1, "BACKUP_META", ""),
    "unsafe_mode": (1, "BACKUP_META", ""),
    "reuse_boot": (1, "BACKUP_PATH", ""),
    "missing_file": (1, "BACKUP_BOOT", ""),
    "full_init": (1, "BACKUP_INIT", ""),
    "short_backup": (1, "BACKUP_META", ""),
    "bad_backup": (1, "BACKUP_HASH", ""),
    "inode": (1, "BACKUP_ID", ""),
    "swap_after_first": (1, "BACKUP_ID", ""),
    "swap_before_check": (1, "BACKUP_ID", ""),
    "repair_swap": (1, "BACKUP_ID", "i b"),
}


def trial(base, name, shell, package, pin, entry, init, binding, old_b, old_i, tools):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = Path(tmp)
        stage = "data/adb/ksu/anykernel3-TEST410"
        for directory in ("system/bin", "dev/block/by-name", stage + "/tmp",
                          "metadata/ota/snapshots", "model-only", "sys/class/block"):
            (root / directory).mkdir(parents=True)
        (root / "data/adb/ksu").chmod(0o700)
        (root / stage).chmod(0o700)
        for app in ("id", "basename", "awk", "tr", "cat", "cut", "tail", "od", "mkdir", "grep", "flock", "unzip",
                    "ls", "timeout", "readlink", "cmp", "printf", "mv"):
            (root / "system/bin" / app).symlink_to((Path("/usr/bin") / app).resolve(strict=True))
        for app in ("mktemp", "getprop", "uname", "service", "dd", "sha256sum", "stat", "blockdev", "getenforce"):
            dst = root / "system/bin" / app
            shutil.copyfile(HERE / "model-android410.sh", dst)
            dst.chmod(0o755)
        sentinel = root / "data/adb/ksu/sentinel"
        write(sentinel, b"")
        sentinel.chmod(0o600)
        write(root / "model-only/isolated", "test")
        write(root / "data/adb/ksud", "fixture")
        write(root / stage / ENTRY, entry)
        write(root / "proc/modules", "" if name == "no_lkm" else "kernelsu 0 0 - Live 0\n")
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
        initial = STOCK_INIT if clean else old_i
        before = (digest(block / "b"), digest(block / "i"))
        # Synthetic permits exist only in the fixture. The device is never addressed.
        permit = root / "data/adb/ksu/dodge-354-r410.allow"
        legacy = permit.with_name("dodge-354.allow")
        if name == "legacy_auth":
            write(legacy, "old")
        if name == "legacy_link":
            legacy.symlink_to("missing")
        if name == "auth_link":
            permit.symlink_to("missing")
        elif name not in ("check", "clean_check", "swap_before_check", "legacy_link"):
            auth = ["DODGE-354-B-PAIR-AND-REPAIR", pin, boot_id, initial]
            bad = {"wrong_zip": 1, "stale": 2, "bad_source": 3}
            if name in bad:
                auth[bad[name]] = "invalid"
            write(permit, " ".join(auth) + "\n")
            permit.chmod(0o666 if name == "bad_mode" else 0o600)
        permit_present = os.path.lexists(permit)
        model_binding = sha256(("dodge-r410:" + old_i).encode("ascii")).hexdigest()
        env = dict(PATH="/usr/bin", CASE=name, MODEL_BOOT=old_b, MODEL_BIND=model_binding,
                   STOCK_BOOT=STOCK_BOOT, PACKAGE_BIND=binding, LC_ALL="C",
                   POSTINSTALL="" if name == "recovery" else "/" + stage)
        cmd = ["bwrap", "--unshare-user", "--uid", "0", "--gid", "0", "--die-with-parent", "--cap-drop", "ALL",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
               "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
               "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(package), "/archive.zip"]
        for d in ("system", "data", "proc", "metadata", "sys", "dev/block", "postinstall", "model-only"):
            if (root / d).is_dir():
                cmd += ["--bind", str(root / d), "/" + d]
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
        if name in ("temp_fail", "collision", "symlink", "hardlink", "wrong_path", "unsafe_mode",
                    "legacy_auth", "legacy_link", "bind_error", "bind_mismatch"):
            require(not backups, "unexpected backup attempt")
        if name == "collision":
            target = (root / "model-only/boot").read_text().strip()
            require((root / target.lstrip("/")).read_bytes() == b"keep", "collision overwrite")
        if name == "missing_file":
            target = (root / "model-only/boot").read_text().strip()
            require(not os.path.lexists(root / target.lstrip("/")), "dd created missing file")
        if name in ("check", "clean_check", "pair", "clean", "full_init", "swap_after_first",
                    "swap_before_check", "repair_swap") or writes:
            require(backups == ["boot", "init"], "backup sequence")
        if code in (0, 20):
            require((b"R410 " + reason.encode()) in result.stdout, "unexpected version")
            require((root / "model-only/bind").exists() == (not clean), "binding route")
            require((b"NO_FLASH" in result.stdout) == (code == 20), "mode marker")
            for part, expected in zip(("boot", "init"), before):
                target = (root / ("model-only/" + part)).read_text().strip()
                p = root / target.lstrip("/")
                require(p.parent == root / stage / "tmp/anykernel" and
                        re.fullmatch("prior-" + part + r"\.[a-zA-Z0-9]{6}", p.name), "backup path")
                meta = p.lstat()
                require(meta.st_nlink == 1 and stat.S_IMODE(meta.st_mode) == 0o600 and
                        meta.st_uid == os.getuid() and digest(p) == expected, "backup mismatch")
        if not writes:
            require(os.path.lexists(permit) == permit_present, "unexpected permit consumption")
            require((digest(block / "b"), digest(block / "i")) == before, "unexpected file change")
        else:
            require(not os.path.lexists(permit), "approval not consumed")
            b, i = digest(block / "b"), digest(block / "i")
            if name in ("both", "repair_swap"):
                require(b not in (RECIPE, old_b), "expected partial change not simulated")
            else:
                require(b == (RECIPE if code == 0 else old_b), "boot outcome")
            if name != "broken_init":
                require(i == (old_i if name in ("refuse", "partial_init") else STOCK_INIT), "init outcome")
            else:
                require(i != STOCK_INIT, "concurrent change not simulated")
        return {"case": name, "exit": code, "marker": reason, "writes": writes.split(), "backup_attempts": backups}


def exercise(package, pin, shell, cases, tools, pins, jobs):
    require(digest(package) == pin, "unexpected ZIP")
    for key, tool in tools.items():
        require(os.access(tool, os.X_OK) and digest(tool) == pins[key], key + " identity")
    with zipfile.ZipFile(package) as z:
        require(len(set(z.namelist())) == len(z.namelist()), "duplicate ZIP members")
        entry, init = z.read(ENTRY), z.read("init_boot.img")
        script = z.read("anykernel.sh")
        targets = re.findall(rb"(?m)^INIT_LKM_BIND=([0-9a-f]{64})$", script)
        require(len(targets) == 1 and b"INIT_LKM=" not in script, "expected public R4.10 binding")
        binding = targets[0].decode("ascii")
        require(sha256(init).hexdigest() == STOCK_INIT and sha256(z.read("boot.img")).hexdigest() == RECIPE,
                "unexpected images")
    old_b = sha256(b"boot fixture".ljust(100663296, b"\0")).hexdigest()
    old_i = sha256(b"LKM fixture".ljust(8388608, b"\0")).hexdigest()
    with tempfile.TemporaryDirectory() as work, ThreadPoolExecutor(max_workers=jobs) as pool:
        def run_case(case):
            return trial(work, case, shell, package, pin, entry, init, binding, old_b, old_i, tools)
        outcomes = list(pool.map(run_case, cases))
    require(digest(package) == pin, "ZIP changed")
    return dict(zip_sha256=pin, simulator="Linux bubblewrap and files", shell=shell,
                real_blocks=False, actual_manager=False, lkm_source="synthetic fixture",
                host_tools_sha256={k: pins[k] for k in tools}, results=outcomes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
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
    print(json.dumps(exercise(args.package.absolute(), args.trusted_sha256, args.shell,
                              args.case or CASES, tools, pins, args.jobs), indent=2))
