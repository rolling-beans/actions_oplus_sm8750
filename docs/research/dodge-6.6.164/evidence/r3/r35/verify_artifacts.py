#!/usr/bin/env python3
"""Read two unpacked diagnostics. Optionally run host probes from separate pinned sources."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "r33"
sys.path.insert(0, str(PREV))
from check_351 import check, digest, load, dm, diag
import dodge_gate as gate
import zram_link


def manifest(path, rec):
    with gzip.open(path) as f:
        data = f.read()
    rows = {k: [mode, h] for mode, h, k in map(json.loads, data.splitlines())}
    check(len(rows) == len(data.splitlines()) == rec["entries"] and
          digest(data) == rec["sha256_uncompressed"], "manifest " + path.name)
    return rows


def files(root, index):
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    check(actual == index.keys(), "file list")
    for p in actual:
        raw = (root / p).read_bytes()
        check(index[p] == dict(size=len(raw), sha256=sha256(raw).hexdigest()), p)


def verify_link(root):
    p, e, k = (root / n for n in ("production-evidence", "experiment-evidence", "kout"))
    for name, value in load(p / "preflight.json")["identity"].items():
        name = {"dependency_versions": "dependency-versions.json",
                "dynamic_resolved": "dynamic-resolved.json"}.get(name, name)
        check(gate.prod.digest((p if (p / name).is_file() else e) / name) == value, name)
    check(load(p / "selection.json") == load(gate.BASE / "selection.json"), "inputs")
    cfg = (k / ".config").read_bytes()
    check(cfg == (root / "resolved-kernel.config").read_bytes()
          == (p / "embedded.config").read_bytes(), "IKCONFIG bytes")
    zram_link.require_config(cfg.decode())
    check(gate.config_delta(k / ".config") == load(p / "config-delta.json"), "config delta")
    table = diag.symvers(k / "vmlinux.symvers")
    check(gate.diff(gate.old_exports(), table) == load(p / "exports-delta.json"), "exports")
    check(gate.layout_delta(load(e / "btf-layouts.json")["layouts"]) ==
          load(p / "btf-delta.json"), "layouts")
    linked = load(p / "linked-report.json")
    checks = gate.prod.exact_linked_checks(gate.prod.read_contract(), e, k / "vmlinux.symvers")
    check(all(linked["checks"][name] == ok for name, ok in checks.items()), "linked checks")
    check((p / "image.sha256").read_text().split()[0] == linked["image_sha256"], "Image reference")
    args = (k / "autofdo-linker-args.log").read_text().splitlines()
    check(len(set(args)) == 1 and args[0].startswith("--lto-sample-profile=")
          and args[0].endswith("/kernel.afdo"), "LLD")
    cmds = list(e.glob("*-kmi/.*.o.cmd"))
    check(len(cmds) == 5 and all(all(s in cmd.read_text() for s in
          ("-mcpu=oryon-1", "-flto=thin", "-fprofile-sample-use=")) for cmd in cmds), "object flags")
    # Use the suffix reported on the runner. A fresh extraction would require the Image.
    review = load(p / "module-review.json")
    check(review["vermagic_suffix"] == "SMP preempt mod_unload modversions aarch64", "vermagic")
    kernel = {n: int(row[0], 16) for n, row in table.items()}
    for version, rel in dm.rom.read_tables().items():
        if version not in ("13.1", "13.2"):
            continue
        cases = load(p / ("kmi-" + version + ".json"))["cases"]
        for early in ([False, True] if version == "13.2" else [False]):
            name = "vendor_boot" if early else "dlkm"
            row = dm.rom.check(rel, kernel, early)
            current = {key: sorted(v) if isinstance(v, set) else v for key, v in row.items()}
            check(json.loads(json.dumps(current)) == cases[name], (version, name))
            if version == "13.2":
                inv = dm.inventory(rel, early, kernel, table, review["vermagic_suffix"])
                check(json.loads(json.dumps(inv)) == review[name], "loader " + name)
    rel = dm.rom.read_tables()["13.2"]
    zram = gate.zram_review(k, table, rel)
    check(json.loads(json.dumps(zram)) == load(p / "zram-provider.json"), "zram")
    allow, protected = [dm.symbols(k, name) for name in ("unprotected", "protected_exports")]
    check((len(allow), len(protected)) == (0, 512), "GKI counts")
    check(dm.policy(rel, dm.rows("dlkm"), kernel, allow, protected)
          == review["conditional_gki_denials"], "GKI policy")
    check(json.loads(json.dumps(diag.first_requests(k, table))) ==
          load(p / "first-requests.json"), "first requests")


def compare(old, new, prepared=None):
    before, after = [path / "production-evidence" for path in (old, new)]
    sides = []
    for side in (before, after):
        merge = load(side / "source-merge.json")
        manifest(side / "base-files.jsonl.gz", merge["base_manifest"])
        rows = manifest(side / "prepared-files.jsonl.gz", load(side / "prepared-manifest.json"))
        sides.append(rows)
    a, b = sides
    changes = {p: [a.get(p), b.get(p)] for p in sorted(a.keys() | b.keys()) if a.get(p) != b.get(p)}
    cmd = load(HERE.parent / "preboot/cmdline.json")
    check(all(b[p][1] == h for p, h in cmd["inputs"].items()), "cmdline inputs")
    review = load(HERE.parent / "r34/pm.json")["sources_37_351"]
    check(all(a[p][1] == h[1] for p, h in review.items()), "PM reference")
    zram = load(HERE / "zram.json")
    check(all(b[p][1] == h for p, h in zram["source_sha256"].items()), "zRAM inputs")
    check(zram_link.inspect((new / "experiment-evidence/vmlinux.btf").read_bytes()) == zram["btf"],
          "linked zRAM")
    for path in (old, new):
        source = (path / "experiment-evidence/source-files.sha256").read_text().splitlines()
        hashes = dict(reversed(s.split("  ", 1)) for s in source)
        check(len(hashes) == len(source) == 45381, "second source inventory")
        if path == old:
            original = hashes
        else:
            check(hashes.keys() == original.keys() and
                  {p: [original[p], hashes[p]] for p in hashes if original[p] != hashes[p]} ==
                  {p: [v[0][1], v[1][1]] for p, v in changes.items()}, "second manifest delta")
    check(load(after / "series.json") == load(gate.dodge_series.MANIFEST), "applied manifest")
    check(changes == load(HERE / "changes.json"), "prepared delta")
    if prepared is not None:
        import pm_check
        from check_352 import verify_changes
        verify_changes(review, changes)
        for path in ("kernel/time/timer.c", "kernel/time/time.c", "kernel/time/alarmtimer.c",
                     "kernel/power/wakelock.c", "drivers/base/power/wakeup.c", "include/linux/jiffies.h",
                     "include/linux/ktime.h", "include/linux/pm_wakeup.h"):
            check(pm_check.digest(prepared / path) == b[path][1], "replay " + path)
        check(pm_check.run(prepared) == load(HERE.parent / "r34/pm.json")["stock"], "PM host probe")
        check(zram_link.check(new, prepared) == zram, "zRAM host probe")
    return changes


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("old", type=Path)
    cli.add_argument("new", type=Path)
    cli.add_argument("--prepared", type=Path, help="trusted prepared kernel sources for optional C tests")
    args = cli.parse_args()
    for path, ref in [(args.old, PREV), (args.new, HERE)]:
        files(path, load(ref / "ci.json")["artifact"]["entries"])
        verify_link(path)
    print("Replayed both artifacts, changed prepared paths", sorted(compare(args.old, args.new, args.prepared)))
