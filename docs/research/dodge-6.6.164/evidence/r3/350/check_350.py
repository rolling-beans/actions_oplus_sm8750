#!/usr/bin/env python3
"""Replay run 350 from retained metadata. No kernel, keyring or device access."""
import csv
import hashlib
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DOC = HERE.parents[2]
ROOT = DOC.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / ".github/scripts"))
import dodge_gate as gate
import dodge_modules as modules
import dodge_susfs as context


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replay():
    ci = json.loads((HERE / "ci.json").read_bytes())
    reports = json.loads((HERE / "reports.json").read_bytes())
    review = json.loads((HERE / "review.json").read_bytes())
    retained = ci["artifact"]["entries"]
    run = ci["run"]
    check(run["head_sha"] == "75d2639071783cc83121cef5879d288c7f33ef19"
          and run["id"] == 51676350065 and run["attempt"] == 1, "wrong run")
    check(run["conclusion"] == "failure" and not ci["release_allowed"], "diagnostic only")
    check(len(retained) == 87 and len(reports) == 20, "inventory")
    for name, data in reports.items():
        sources = [k for k in retained if k.partition("/")[2] == name]
        encoded = (json.dumps(data, indent=2) + "\n").encode()
        check(len(sources) == 1 and digest(encoded) == retained[sources[0]]["sha256"], name)
    series = gate.dodge_series.MANIFEST.read_bytes()
    check(len(json.loads(series)) == 34 and digest(series) ==
          retained["production-evidence/series.json"]["sha256"], "series")
    linked = reports["linked-report.json"]
    checks = linked["checks"]
    failures = {"all_13_2_and_early", "exact_rc2_build_config", "exact_rc2_linked_exports",
                "module_policy_and_dependencies", "unique_zsmalloc"}
    check(len(checks) == 56 and {k for k, v in checks.items() if v is not True} == failures
          and linked["status"] == "REVIEW_REQUIRED" and linked["release_allowed"] is False
          and linked["boot_tested"] is False, "linked gate")
    print("20 reports, 34 patches, 51/56 linked checks, 5 known failures")
    for name in ("susfs-dry-run.txt", "susfs-apply.txt", "kmi-13.2.txt", "kmi-13.1.txt"):
        check(digest((HERE / name).read_bytes()) == retained["production-evidence/" + name]["sha256"], name)
    receipt = reports["susfs-context.json"]
    check(receipt["source_sha256"] == context.SOURCE and receipt["adapted_sha256"] == context.ADAPTED
          and receipt["before"] == context.BEFORE and receipt["after"] == context.AFTER
          and receipt["payload_identical"] and receipt["reverse_checked"], "R3.1 hashes")
    for stage, expected in context.LOGS.items():
        check(digest((HERE / f"susfs-{stage}.txt").read_bytes()) == expected, stage)
    with tempfile.TemporaryDirectory() as work:
        kout = Path(work)
        for src, name in (("kernel.config.xz", ".config"), ("vmlinux.symvers.xz", "vmlinux.symvers")):
            raw = lzma.decompress((HERE / src).read_bytes())
            check(digest(raw) == retained["kout/" + name]["sha256"], name)
            (kout / name).write_bytes(raw)
        gen = kout / "include/generated"
        gen.mkdir(parents=True)
        for src in [HERE / "modules.builtin", *HERE.glob("gki_module_*.h")]:
            dest = (kout if src.name == "modules.builtin" else gen) / src.name
            raw = src.read_bytes()
            check(digest(raw) == retained["kout/" + str(dest.relative_to(kout))]["sha256"], src.name)
            dest.write_bytes(raw)
        cfg = kout / ".config"
        for name in ("resolved-kernel.config", "production-evidence/embedded.config"):
            check(retained[name]["sha256"] == digest(cfg.read_bytes()), name)
        check(gate.config_delta(cfg) == reports["config-delta.json"]
              and not gate.required_mismatches(gate.prod.config(cfg)), "profile")
        check(cfg.read_text().splitlines().count("# CONFIG_ZRAM_WRITEBACK is not set") == 1,
              "writeback must be explicitly off")
        sym = kout / "vmlinux.symvers"
        table = gate.prod.symvers(sym)
        delta = gate.diff(gate.old_exports(), table)
        check(len(table) == 17555 and len(delta) == 455, "export comparison")
        export_report = kout / "exports-delta.json"
        gate.prod.dump(export_report, delta)
        check(digest(export_report.read_bytes()) ==
              retained["production-evidence/exports-delta.json"]["sha256"], "exports-delta")
        for symbol, crc in gate.NEW_EXPORTS.items():
            check(table[symbol] == [crc, "vmlinux", "EXPORT_SYMBOL_GPL"], symbol)
        rom = gate.rom.read_tables()["13.2"]
        needed = set().union(*(row.keys() for row in rom["imports"].values()))
        check(delta.keys() & needed == set(gate.NEW_EXPORTS), "affected imports")
        for tag, code in (("13.2", 2), ("13.1", 1)):
            result = subprocess.run([sys.executable, DOC / "kmi/check_kmi.py", sym, "--rom", tag],
                                    stdout=subprocess.PIPE, check=False)
            check(result.returncode == code and result.stdout == (HERE / f"kmi-{tag}.txt").read_bytes(),
                  "KMI " + tag)
            print(result.stdout.decode().rstrip())
        zram = gate.zram_review(kout, table, rom)
        check(json.loads(json.dumps(zram)) == reports["zram-provider.json"], "provider model")
        check(zram["builtin_paths_ok"] and zram["zs_gpl_crc_ok"] and zram["early_swap_export_ok"]
              and zram["raw_expected_only"] and zram["runtime_writeback"] is None, "zRAM evidence")
        mod = reports["module-review.json"]
        kernel = gate.rom.read_kernel(sym)
        for scope in ("dlkm", "vendor_boot"):
            row = modules.inventory(rom, scope == "vendor_boot", kernel, table, mod["vermagic_suffix"])
            check(json.loads(json.dumps(row)) == mod[scope], scope)
        policy = modules.policy(rom, modules.rows("dlkm"), kernel,
                                modules.symbols(kout, "unprotected"), modules.symbols(kout, "protected_exports"))
        check(policy == mod["conditional_gki_denials"], "GKI model")
        for lib in ("zstd", "lz4"):
            row = reports[f"{lib}-kmi/linked-report.json"]
            expected = gate.prod.read_contract()["objects"][lib]["object_crc"]
            check(row["object_crc"] == expected and all(table[n][0] == v for n, v in expected.items()),
                  lib + " CRCs")

    selected = json.loads(lzma.decompress((HERE / "btf-selected.json.xz").read_bytes()))
    check(selected["btf_sha256"] == retained["experiment-evidence/vmlinux.btf"]["sha256"], "BTF source ID")
    layouts = selected["layouts"]
    names = (gate.btf.REQUIRED | gate.prod.LZ4_REQUIRED | gate.btf.OPTIONAL)
    check(gate.layout_delta({n: v for n, v in layouts.items() if n in names}) == reports["btf-delta.json"],
          "contract BTF layouts")
    with (DOC / "evidence/abi/btf-typed.tsv").open() as f:
        baseline = {r["name"]: r for r in csv.DictReader(f, delimiter="\t")}
    for label in ("343", "348", "stock"):
        key = "canonical_sha_" + label
        used = [n for n in baseline if n in layouts and baseline[n][key]]
        changed = sorted(n for n in used if [gate.prod.canonical(v) for v in layouts[n]] != [baseline[n][key]])
        expected = review["additional"]["btf"]["matched_to"][label]
        check(len(used) == expected["compared"] and changed == expected["different"], "BTF " + label)
    for name, fields in (("zram", "backing_dev wb_limit_lock wb_limit_enable bd_wb_limit bdev bitmap nr_pages"),
                         ("zram_stats", "bd_count bd_reads bd_writes")):
        check(len(layouts[name]) == 1, name)
        layout = layouts[name][0]
        check(not ({v[0] for v in layout[3]} & set(fields.split())), name + " writeback fields")
        print(name, layout[2], "bytes, no writeback members")
    print("Run 350 reproduced within the retained evidence. REVIEW_REQUIRED, release_allowed=false")


if __name__ == "__main__":
    replay()
