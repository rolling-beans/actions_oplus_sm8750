"""Simulate read410.sh on Linux with read-only files, a pinned ZIP and no private digest."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r49"))
import test_read49 as previous

CASES = dict(previous.CASES, marker410="PERMIT", link410="PERMIT",
             late_marker="PERMIT", late_marker410="PERMIT", bind_error="BIND_READ",
             bad_read="READ", wrong_binding="INIT")
check = previous.check


def seed(root, tag, package):
    with patch.object(previous, "PACKAGE", package):
        previous.seed(root, tag)
    new = root / "data/adb/ksu/dodge-354-r410.allow"
    if tag == "marker410":
        previous.put(new, "invalid")
    if tag == "link410":
        new.symlink_to("missing")
    if tag in ("late_marker", "late_marker410"):
        # Simulate the marker appearing between the two read-only state queries.
        ls = root / "system/bin/ls"
        ls.unlink()  # temporary symlink in the disposable fixture only
        previous.put(ls, """#!/bin/sh
if [ "$*" = "-A /data/adb/ksu" ] && [ -s /model-only/getters ]; then
    case "$CASE" in
      late_marker) echo dodge-354.allow ;;
      late_marker410) echo dodge-354-r410.allow ;;
    esac
fi
exec /usr/bin/ls "$@"
""")
        ls.chmod(0o755)
    # The real script hashes a domain-tagged digest on stdin. Only map the
    # expected synthetic input to the public binding in the unchanged test ZIP.
    digest = root / "system/bin/sha256sum"
    needle = "  sha256sum)\n"
    body = digest.read_text()
    check(body.count(needle) == 1, "unexpected model")
    digest.write_text(body.replace(needle, needle + """    if [ "$#" = 0 ]; then
        [ "$CASE" != bind_error ] || exit 95
        got=$(/usr/bin/sha256sum) || exit 95
        if [ "${got%% *}" = "$EXPECTED" ] && [ "$CASE" != wrong_binding ]; then
            echo "$PUBLIC  -"
        else
            echo "$got"
        fi
        exit 0
    fi
    if [ "$CASE" = bad_read ] && [ "$1" = /dev/block/i ]; then
        echo invalid
        exit 0
    fi
"""))


def run(path, package, binding, shell, tag):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        seed(root, tag, package)
        args = ["bwrap", "--unshare-user", "--die-with-parent", "--cap-drop", "ALL",
                "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
                "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                "--dev", "/dev", "--ro-bind", str(HERE / "read410.sh"), "/read.sh",
                "--bind", str(root / "model-only"), "/model-only"]
        for sub in ("data", "proc", "sys", "dev/block", "system", "metadata"):
            args += ["--ro-bind", str(root / sub), "/" + sub]
        if tag in ("nozip", "modified"):
            args += ["--ro-bind", str(root / "storage"), "/storage"]
        else:
            args += ["--ro-bind", str(path), "/storage/emulated/0/Download/" + package["name"]]
        if shell:
            args += ["--ro-bind", str(shell), "/system/bin/sh"]
        args += ["--chdir", "/", "/system/bin/sh" if shell else "/bin/dash", "/read.sh"]
        daemon = json.loads((HERE.parent / "r48/facts.json").read_text())["manager"]["daemon_sha256"]
        mock = sha256(b"synthetic R4.10 init_boot").hexdigest()
        expected = sha256(b"dodge-r410:" + mock.encode("ascii")).hexdigest()
        env = dict(PATH="/usr/bin", LC_ALL="C", CASE=tag, DAEMON=daemon,
                   MODEL_BOOT=sha256(b"b").hexdigest(), MODEL_LKM=sha256(b"i").hexdigest(),
                   STOCK_LKM=mock, EXPECTED=expected, PUBLIC=binding,
                   STOCK_BOOT="d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e")
        out = subprocess.run(args, env=env, text=True, capture_output=True, timeout=30)
        verdict = "R410 " + ("" if tag == "ok" else "STOP ") + CASES[tag]
        check(mock not in out.stdout + out.stderr, "reference printed")
        check(out.returncode == int(tag != "ok") and out.stdout.split(" |")[0].strip() == verdict,
              (tag, out.returncode, out.stdout[:90], out.stderr[:120]))
        calls = root / "model-only/getters"
        ids = calls.read_text().split() if calls.exists() else []
        check(set(ids) <= set("123467"), "non-getter")
        if tag == "ok":
            check(ids == list("123467") * 2, "repeat getter sequence")
        if tag in ("late_marker", "late_marker410"):
            check(ids == list("123467"), "must stop on repeat state query")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("zip", type=Path)
    cli.add_argument("--mksh", type=Path)
    cli.add_argument("--case", choices=CASES, action="append")
    opt = cli.parse_args()
    package = json.loads((HERE / "package.json").read_text())
    check(package["name"] == "Dodge-6.6.164-354-R4.10-AnyKernel3-B-TEST.zip", "candidate name")
    check(opt.zip.is_file() and sha256(opt.zip.read_bytes()).hexdigest() == package["sha256"], "ZIP")
    check("pin49=" + package["sha256"] in (HERE / "read410.sh").read_text().splitlines(), "pin")
    if opt.mksh:
        check(sha256(opt.mksh.read_bytes()).hexdigest() == previous.MKSH["exe_sha256"], "mksh")
    with zipfile.ZipFile(opt.zip) as z:
        script = z.read("anykernel.sh")
        check(not re.search(rb"(?m)^INIT_LKM=", script), "raw reference in ZIP")
        public, = re.findall(rb"(?m)^INIT_LKM_BIND=([a-f0-9]{64})$", script)
    for case in opt.case or CASES:
        run(opt.zip.resolve(), package, public.decode(), opt.mksh.resolve() if opt.mksh else None, case)
    print("mksh" if opt.mksh else "dash", len(opt.case or CASES), "OK, simulated only")
