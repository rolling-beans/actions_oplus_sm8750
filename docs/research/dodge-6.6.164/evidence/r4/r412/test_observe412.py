"""Exercise the R4.12 observer in a read-only Linux model, never on a phone."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from observe412 import render

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r410"))
import test_read410 as model

check = model.check
put = model.previous.put
PACKAGE = json.loads((HERE.parent / "r410/package.json").read_text())
BEFORE = json.loads((HERE.parent / "r411/before.json").read_text())
CODES = {"original": 10, "target": 0, "clean": 11, "mixed": 2,
         "boot_read_error": 2, "init_read_error": 2, "unknown_boot": 2,
         "unknown_init": 2, "part": 2, "size": 2, "major": 2, "extra": 2,
         "marker410": 2, "link410": 2, "marker": 2, "cache": 2, "work": 2,
         "daemon": 2, "native": 2, "merging": 2, "wrong_next": 2, "ota": 2}


def run(path, case, shell):
    mock = sha256(b"synthetic R4.12 init_boot").hexdigest()
    binding = json.loads((model.previous.TOOLS / "inputs410.json").read_text())["lkm_binding"]
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        model.seed(root, case, PACKAGE)
        put(root / "observe.sh", render())
        tools = root / "system/bin"
        (tools / "blockdev").symlink_to("stat")
        stat = tools / "stat"
        stat.write_text(stat.read_text().replace('  stat)\n', '''  stat)
    case "$2:$3" in
      %F:/dev/block/x*) echo 'block device'; exit 0 ;;
      %t:/dev/block/x*) echo 103; exit 0 ;;
      %T:/dev/block/x*) echo "${3##*x}"; exit 0 ;;
    esac
'''))
        digest = tools / "sha256sum"
        hashes = BEFORE["partition_sha256"]
        stubs = ""
        for idx, part in enumerate(("vbmeta_b", "vendor_boot_b", "dtbo_b", "recovery_b"), 1):
            node = f"x{idx}"
            put(root / "dev/block" / node, node)
            (root / "dev/block/by-name" / part).symlink_to("../" + node)
            put(root / "sys/class/block" / node / "uevent",
                f"PARTNAME={part}\nMAJOR=259\nMINOR={idx}\n")
            val = hashes[part] if case != "extra" or idx != 2 else "0" * 64
            stubs += f'      /dev/block/{node}) echo {val}; exit 0 ;;\n'
        for node, minor in (("i", 51), ("b", 34)):
            entry = root / "sys/class/block" / node / "uevent"
            major = 1 if case == "major" and node == "b" else 259
            entry.write_text(entry.read_text() + f"MAJOR={major}\nMINOR={minor}\n")
        b = hashes["boot_b"] if case in ("original", "clean") else PACKAGE["boot_sha256"]
        i = mock if case in ("original", "mixed") else PACKAGE["init_boot_sha256"]
        for node, label, value in [("b", "boot", b), ("i", "init", i)]:
            if case == "unknown_" + label:
                value = "0" * 64
            action = "exit 1" if case == label + "_read_error" else f"echo {value}; exit 0"
            stubs += f'      /dev/block/{node}) {action} ;;\n'
        digest.write_text(digest.read_text().replace("  sha256sum)\n",
            '  sha256sum)\n    case "$1" in\n' + stubs + '    esac\n'))
        args = ["bwrap", "--unshare-user", "--die-with-parent", "--cap-drop", "ALL",
                "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
                "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                "--dev", "/dev", "--ro-bind", str(root / "observe.sh"), "/read.sh",
                "--bind", str(root / "model-only"), "/model-only"]
        for sub in ("data", "proc", "sys", "dev/block", "system", "metadata"):
            args += ["--ro-bind", str(root / sub), "/" + sub]
        args += ["--ro-bind", str(path), "/storage/emulated/0/Download/" + PACKAGE["name"]]
        if shell:
            args += ["--ro-bind", str(shell), "/system/bin/sh"]
        args += ["--chdir", "/", "/system/bin/sh" if shell else "/bin/dash", "/read.sh"]
        daemon = json.loads((HERE.parent / "r48/facts.json").read_text())["manager"]["daemon_sha256"]
        env = dict(PATH="/usr/bin", LC_ALL="C", CASE=case, DAEMON=daemon,
                   EXPECTED=sha256(b"dodge-r410:" + mock.encode()).hexdigest(), PUBLIC=binding)
        out = subprocess.run(args, env=env, text=True, capture_output=True, timeout=30)
        check(mock not in out.stdout + out.stderr, "unexpected digest disclosure")
        check(out.returncode == CODES[case] and "R412 " in out.stdout,
              (case, out.returncode, out.stdout, out.stderr))
        check(("R412 TARGET_BYTES" in out.stdout) == (case == "target"), case)
        for part in [*hashes, "init_boot_b"]:
            check(part + "=" in out.stdout, (case, part))
        if case in ("boot_read_error", "major", "size"):
            check("boot_b=ERROR init_boot_b=CLEAN37" in out.stdout, case)
        if case == "part":  # R4.9 seeds both PARTNAME entries as boot_a
            check("boot_b=ERROR init_boot_b=ERROR" in out.stdout, (case, out.stdout))
        if case == "init_read_error":
            check("boot_b=TEST354 init_boot_b=ERROR" in out.stdout, case)
        if case == "mixed":
            check("boot_b=TEST354 init_boot_b=KNOWN_LKM" in out.stdout, case)
        if case in ("link410", "marker410", "marker"):
            check("STOP PERMIT" in out.stdout and "init_boot_b=CLEAN37" in out.stdout, case)
        if case == "extra":
            check("vendor_boot_b=UNKNOWN" in out.stdout, case)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("zip", type=Path)
    cli.add_argument("--mksh", type=Path)
    opt = cli.parse_args()
    check(sha256(opt.zip.read_bytes()).hexdigest() == PACKAGE["sha256"], "ZIP")
    if opt.mksh:
        check(sha256(opt.mksh.read_bytes()).hexdigest() == model.previous.MKSH["exe_sha256"], "mksh")
    for tag in CODES:
        run(opt.zip.resolve(), tag, opt.mksh.resolve() if opt.mksh else None)
    print("mksh" if opt.mksh else "dash", len(CODES), "OK, simulated only")
