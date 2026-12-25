"""Run read49.sh on read-only synthetic volumes, never against a device."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[5] / "tools/dodge-ak3"
PACKAGE = json.loads((HERE.parent / "r48/package.json").read_text())
MKSH = json.loads((HERE.parent / "r48/facts.json").read_text())["host_mksh"]
CASES = {
    "ok": "READ_OK", "marker": "PERMIT", "link": "PERMIT", "work": "MANAGER_WORKSPACE",
    "wrong_dir": "KSU_DIR", "permissive": "CONTEXT", "wrong_rom": "ROM", "no_lkm": "KERNEL",
    "slot_a": "SLOT", "wrong_next": "HAL_1", "spoofed_b": "HAL_2", "merging": "HAL_4",
    "unbootable": "HAL_6", "unsuccessful": "HAL_7", "hal_error": "HAL_1", "ota": "OTA_STATE",
    "snap": "SNAPSHOTS", "snapboot": "SNAPSHOT_BOOT", "misc": "MISC", "nozip": "ZIP_PATH",
    "modified": "ZIP_HASH", "daemon": "DAEMON", "part": "PARTNAME", "boot": "BOOT",
    "init": "INIT", "low": "SPACE", "unreadable": "SPACE_READ", "unknown": "SPACE_FORMAT",
    "other_app": "APP_VERSION", "path": "APP_PATH", "layout": "APP_LAYOUT",
    "native": "APP_KSUD", "cache": "MANAGER_CACHE",
}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())


def seed(r, tag):
    for sub in ("system/bin", "dev/block/by-name", "sys/class/block", "metadata/ota/snapshots",
                "model-only", "proc", "data/adb/ksu", "storage/emulated/0/Download"):
        (r / sub).mkdir(parents=True)
    for n in ("awk", "tr", "cut", "od", "grep", "unzip", "ls", "timeout", "readlink", "printf"):
        (r / "system/bin" / n).symlink_to((Path("/usr/bin") / n).resolve(strict=True))
    for n in ("service", "getprop", "id", "uname", "stat", "sha256sum", "getenforce"):
        app = r / "system/bin" / n
        shutil.copyfile(TOOLS / "model-android.sh", app)
        app.chmod(0o755)
    put(r / "system/bin/sh", "")
    pm = r / "system/bin/pm"
    put(pm, """#!/bin/sh
case "$*" in
    'list packages --show-versioncode com.resukisu.resukisu')
        v=35351
        [ "$CASE" = other_app ] && v=35352
        echo "package:com.resukisu.resukisu versionCode:$v" ;;
    'path com.resukisu.resukisu')
        [ "$CASE" = path ] && exit 1
        echo package:/data/app/fixture/base.apk ;;
    *) exit 88 ;;
esac
""")
    pm.chmod(0o755)
    if tag != "layout":
        put(r / "data/app/fixture/base.apk", "fixture")
    if tag == "cache":
        put(r / "data/user/0/com.resukisu.resukisu/cache/anykernel3.zip", "occupied")
    put(r / "data/app/fixture/lib/arm64/libksud.so", "fixture")
    digest = r / "system/bin/sha256sum"
    digest.write_text(digest.read_text().replace('      /data/adb/ksud)',
        '      /data/app/fixture/lib/arm64/libksud.so)\n'
        '        if [ "$CASE" = native ];then echo changed;else echo "$DAEMON";fi ;;\n'
        '      /data/adb/ksud)'))
    df = r / "system/bin/df"
    put(df, """#!/bin/sh
[ "$*" = "-k /data" ] || exit 85
echo "Filesystem 1K-blocks Used Available Use% Mounted on"
case "$CASE" in
  unreadable) exit 1 ;;
  unknown) echo 'unknown' ;;
  low) echo 'mock 1048576 524289 524287 51% /data' ;;
  *) echo 'mock 1048576 524288 524288 50% /data' ;;
esac
""")
    df.chmod(0o755)
    put(r / "model-only/isolated", "test")
    put(r / "data/adb/ksud", "fixture")
    put(r / "proc/modules", "" if tag == "no_lkm" else "kernelsu 0 0 - Live 0\n")
    suffix = "_a" if tag == "slot_a" else "_b"
    put(r / "proc/bootconfig", 'androidboot.slot_suffix = "' + suffix + '"\n')
    put(r / "metadata/ota/state", "1" if tag == "ota" else "")
    if tag == "snap":
        put(r / "metadata/ota/snapshots/pending", "x")
    if tag == "snapboot":
        put(r / "metadata/ota/snapshot-boot", "x")
    folder = r / "data/adb/ksu"
    if tag == "wrong_dir":
        folder.rmdir()
    if tag == "marker":
        put(folder / "dodge-354.allow", "invalid")
    if tag == "link":
        (folder / "dodge-354.allow").symlink_to("missing")
    if tag == "work":
        (folder / "anykernel3-busy").mkdir()
    put(r / "dev/block/by-name/misc", bytes(32768) + bytes.fromhex(
        "02b00a74560000" if tag == "misc" else "02b00a74560001"))
    for name, part in (("i", "init_boot_b"), ("b", "boot_b")):
        changed = (tag, name) in (("boot", "b"), ("init", "i"))
        put(r / "dev/block" / name, name + ("!" if changed else ""))
        (r / "dev/block/by-name" / part).symlink_to("../" + name)
        put(r / "sys/class/block" / name / "uevent",
            "PARTNAME=" + ("boot_a" if tag == "part" else part) + "\n")
    dst = r / "storage/emulated/0/Download" / PACKAGE["name"]
    if tag == "modified":
        put(dst, b"wrong bytes")


def run(package, lkm, shell, tag):
    with tempfile.TemporaryDirectory() as td:
        r = Path(td)
        seed(r, tag)
        args = ["bwrap", "--unshare-user", "--die-with-parent", "--cap-drop", "ALL",
                "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
                "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                "--dev", "/dev", "--ro-bind", str(HERE / "read49.sh"), "/read.sh",
                "--bind", str(r / "model-only"), "/model-only"]
        for sub in ("data", "proc", "sys", "dev/block", "system", "metadata"):
            args += ["--ro-bind", str(r / sub), "/" + sub]
        if tag in ("nozip", "modified"):
            args += ["--ro-bind", str(r / "storage"), "/storage"]
        else:
            args += ["--ro-bind", str(package), "/storage/emulated/0/Download/" + PACKAGE["name"]]
        if shell:
            args += ["--ro-bind", str(shell), "/system/bin/sh"]
        args += ["--chdir", "/", "/system/bin/sh" if shell else "/bin/dash", "/read.sh"]
        daemon = json.loads((HERE.parent / "r48/facts.json").read_text())["manager"]["daemon_sha256"]
        env = dict(PATH="/usr/bin", LC_ALL="C", CASE=tag, DAEMON=daemon, MODEL_BOOT=sha256(b"b").hexdigest(),
                   MODEL_LKM=sha256(b"i").hexdigest(), STOCK_LKM=lkm,
                   STOCK_BOOT="d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e")
        out = subprocess.run(args, env=env, text=True, capture_output=True, timeout=30)
        expected = "R49 " + ("" if tag == "ok" else "STOP ") + CASES[tag]
        check(out.returncode == int(tag != "ok") and out.stdout.split(" |")[0].strip() == expected,
              (tag, out.returncode, out.stdout[:90], out.stderr[:120]))
        check(lkm not in out.stdout + out.stderr, "private reference printed")
        calls = r / "model-only/getters"
        if calls.exists():
            ids = calls.read_text().split()
            check(set(ids) <= set("123467"), "non-getter")
            if tag == "ok":
                check(ids == list("123467") * 2, "repeat getter sequence")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("zip", type=Path)
    cli.add_argument("--mksh", type=Path)
    cli.add_argument("--case", choices=CASES, action="append")
    opt = cli.parse_args()
    check(opt.zip.is_file() and sha256(opt.zip.read_bytes()).hexdigest() == PACKAGE["sha256"], "ZIP")
    if opt.mksh:
        check(sha256(opt.mksh.read_bytes()).hexdigest() == MKSH["exe_sha256"], "mksh")
    with zipfile.ZipFile(opt.zip) as z:
        private = re.search(rb"(?m)^INIT_LKM=([a-f0-9]{64})$", z.read("anykernel.sh"))[1].decode()
    for case in opt.case or CASES:
        run(opt.zip.resolve(), private, opt.mksh.resolve() if opt.mksh else None, case)
    print("mksh" if opt.mksh else "dash", len(opt.case or CASES), "OK, simulated only")
