#!/usr/bin/env python3
"""Replay reviewed patch inputs in workflow order. Never use fuzz or skip a phase."""
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import dodge_manifest

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "patches/dodge-6.6.164/series.json"
PHASES = ("polly", "crypto", "unicode", "bore", "opt", "ntsync", "ipc", "lrng", "bbr3")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(row, raw):
    require(digest(raw) == row["source"], "Changed patch " + row["path"])
    if row["phase"] == "crypto":
        raw, cut, _ = raw.partition(b"diff -u a/drivers/block/zram/Kconfig")
        require(cut and re.findall(rb"^--- a/(\S+)", raw, re.M) ==
                [b"lib/Kconfig", b"lib/Makefile", b"crypto/Kconfig", b"crypto/Makefile"],
                "Unexpected LZ4K/KD scope")
    if row.get("context"):
        lines = raw.decode("utf-8").splitlines(True)
        for number, old, new in row["context"]:
            require(lines[number - 1] == " " + old + "\n", "Only context lines may be rebased")
            lines[number - 1] = " " + new + "\n"
        raw = "".join(lines).encode()
    require(digest(raw) == row["applied"], "Changed applied patch " + row["path"])
    return raw


def validate_source(source):
    checks = {
        "drivers/tty/tty_port.c": ["EXPORT_SYMBOL_GPL(tty_port_tty_vhangup);"],
        "drivers/usb/host/xhci.c": ["EXPORT_SYMBOL_GPL(xhci_portsc_readl);",
                                    "EXPORT_SYMBOL_GPL(xhci_portsc_writel);"],
        "kernel/module/main.c": ["if (blacklisted(info->name)) {",
                                 'pr_err("Module %s is blacklisted\\n", info->name);\n\t\treturn -EPERM;'],
        "fs/f2fs/f2fs.h": ["DEFAULT_IO_TIMEOUT\t(msecs_to_jiffies(6))"],
        "kernel/sched/core.c": ["cpuset_locked = false;"],
        "drivers/block/zram/Kconfig": ["default ZRAM_DEF_COMP_LZORLE"],
        "crypto/Kconfig": ["config CRYPTO_LZ4K\n", "config CRYPTO_LZ4KD\n"],
    }
    for path, needles in checks.items():
        text = (source / path).read_text()
        for needle in needles:
            require(needle in text, "Missing " + needle + " in " + path)
    for path in ("arch/arm64/mm/contpte.c", "fs/mbcache.c"):
        text = (source / path).read_text()
        require("pte_val(saturated)" not in text and "mb_cache_has_entry_locked" not in text,
                "Optional experiment present in control")
    require(not any(source.rglob("*.rej")), "Outstanding patch rejects")


def apply(w, phase):
    source = w / "kernel_workspace/common"
    log = w / "production-evidence/series.json"
    manifest = json.loads(MANIFEST.read_text())
    require(len(manifest) == 34 and sum(r["phase"] == "opt" for r in manifest) == 24,
            "Incomplete R2 series")
    done = json.loads(log.read_text()) if log.exists() else []
    require(done == manifest[:len(done)], "Changed series journal")
    if phase == "verify":
        require(done == manifest, "Not all phases completed")
        validate_source(source)
        info = dodge_manifest.capture(source, log.parent / "prepared-files.jsonl.gz")
        (log.parent / "prepared-manifest.json").write_text(json.dumps(info, indent=2) + "\n")
        return
    require(phase in PHASES and len(done) < len(manifest) and
            phase == manifest[len(done)]["phase"], "Wrong phase " + phase)
    for row in manifest:
        if row["phase"] != phase:
            continue
        path = row["path"]
        actual = (w if path.startswith("ci-tools/") else w / "kernel_workspace") / path
        data = prepare(row, actual.read_bytes())
        print(phase, path, row["applied"], flush=True)
        for options in (["--check"], [], ["--reverse", "--check"]):
            sp.run(["git", "apply", "-p1", *options, "-"], input=data, cwd=source, check=True)
        done.append(row)
        log.write_text(json.dumps(done, indent=2) + "\n")


if __name__ == "__main__":
    apply(Path(sys.argv[1]).resolve(), sys.argv[2])
