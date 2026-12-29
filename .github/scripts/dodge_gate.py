#!/usr/bin/env python3
"""Dodge .164 diagnostics. Do not grant the old production contract to a new Image."""
import csv
import hashlib
import json
import lzma
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

import dependency_btf_layout as btf
import dependency_versions as deps
from dependency_kmi_gate import diff
import production_refresh as prod
import dodge_merge
import dodge_modules
import dodge_series

DOC = Path(__file__).resolve().parents[2] / "docs/research/dodge-6.6.164"
BASE = DOC / "evidence/ci/343"
sys.path.insert(0, str(DOC / "kmi"))
import check_kmi as rom

# Always check the resolved configuration. Never normalize a missing option to n.
REQUIRED = {"HZ": "250", "ZSMALLOC": "y", "ZRAM": "y", "ZSMALLOC_CHAIN_SIZE": "8",
            "ZRAM_DEF_COMP": '"lzo-rle"', "MIN_BASE_SLICE_NS": "2000000"}
REQUIRED.update(dict.fromkeys("""
HZ_250 ARM64_4K_PAGES ARM64_CONTPTE SCHED_BORE HMBIRD_SCHED SWAP ZRAM_DEF_COMP_LZORLE
CMDLINE_EXTEND ZRAM_MULTI_COMP CRYPTO_LZO CRYPTO_LZ4 CRYPTO_LZ4HC CRYPTO_LZ4K
CRYPTO_LZ4KD CRYPTO_ZSTD CRYPTO_842 FS_MBCACHE EXT4_FS F2FS_FS F2FS_FS_COMPRESSION
F2FS_FS_LZ4 F2FS_FS_ZSTD TTY USB_XHCI_HCD KSU KSU_SUSFS NOMOUNT BBG REKERNEL
DEBUG_INFO_BTF DEBUG_INFO_BTF_MODULES LLVM_POLLY LTO_CLANG_THIN AUTOFDO_CLANG
MODULES MODULE_SIG MODULE_SIG_PROTECT MODVERSIONS WIREGUARD TCP_CONG_BBR3
MQ_IOSCHED_ADIOS MQ_IOSCHED_DEFAULT_ADIOS FUSE_BPF NET_ACT_CONNMARK TCP_CONG_BIC
IP6_NF_TARGET_HL IP_SET NET_SCH_FQ NET_SCH_FQ_CODEL NET_SCH_CAKE NTSYNC LRNG
""".split(), "y"))
REQUIRED.update(dict.fromkeys("""
HZ_100 HZ_300 HZ_1000 MODULE_SIG_FORCE MODULE_ALLOW_MISSING_NAMESPACE_IMPORTS
TRIM_UNUSED_KSYMS CFS_BANDWIDTH CGROUP_PIDS ZSWAP CMDLINE_FORCE ZRAM_WRITEBACK
""".split(), "n"))
REQUIRED["CMDLINE"] = '"console=ttynull stack_depot_disable=on cgroup_disable=pressure kasan.stacktrace=off kvm-arm.mode=protected bootconfig ioremap_guard module_blacklist=zram,zsmalloc"'
REQUIRED = {"CONFIG_" + k: v for k, v in REQUIRED.items()}
NEW_EXPORTS = {"tty_port_tty_vhangup": "0x36ff3bc9",
               "xhci_portsc_readl": "0xeeaa1680", "xhci_portsc_writel": "0x42986242"}
OLD_ONLY = ("__tty_port_tty_hangup", "blk_mq_quiesce_queue_nowait",
            "device_find_any_child", "mhi_prepare_for_transfer_autoqueue")


def need(ok, what):
    if not ok:
        raise ValueError(what)


def load(path):
    return json.loads(path.read_text())


def baseline():
    path = BASE / "dependency-versions-final.json"
    need(prod.digest(path) == "aaeff599d1820d0ae683f18690ad66925b0cec05cb77d6b8a631250635889070",
         "CI 343 dependency evidence changed")
    return load(path)


def selection(w):
    choice = prod.check_selection(prod.read_contract(), w)
    need(choice["reviewed_default"] and choice == load(BASE / "selection.json") and
         not choice["inputs"]["github_release"] and not choice["inputs"]["ksumi_lkm"],
         "R2 requires exactly the 25 CI 343 inputs, with release and packaging disabled")
    return choice


SNAPSHOT = Path(__file__).with_name("dodge-refresh.json")
SNAPSHOT_DIGEST = "c772ca4e27daa449a79ea236f7058ac40d445318a819a66b00de3fb1ca1bf13f"


def snapshot():
    """Only the six dynamic inputs move. Retain the CI 343 configuration and tools."""
    raw = SNAPSHOT.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == SNAPSHOT_DIGEST, "Unreviewed Dodge snapshot")
    spec = json.loads(raw)
    need(set(spec["dynamic"]) == set(spec["expected"]) == set(deps.DYNAMIC),
         "Incomplete Dodge dependency inventory")
    for name, row in spec["dynamic"].items():
        url, ref, _, _ = deps.DYNAMIC[name]
        need(row["repository"] == url, "Different repository " + name)
        if name == "vpnhide":
            ref = "refs/tags/" + row["release_tag"]
        need(row["requested_ref"] == ref, "Different reference " + name)
        deps.checked_sha(row["commit"])
    return spec


def check_snapshot(spec, rows, *, linked=False):
    need(set(rows) == set(spec["dynamic"]), "Different dynamic dependencies")
    for name, row in rows.items():
        required = {**spec["dynamic"][name], **spec["expected"][name], "enabled": True}
        if linked and name == "bakasu":
            required["actual_driver_version_code"] = spec["bakasu_driver"]
        for field, value in required.items():
            need(type(row.get(field)) is type(value) and row[field] == value,
                 "Dodge snapshot mismatch: " + name + "." + field)


def pin(w):
    choice = selection(w)
    ref = baseline()
    spec = snapshot()
    result, exports = {}, {}
    for key, (url, branch, env, _) in deps.DYNAMIC.items():
        row = dict(spec["dynamic"][key], enabled=True)
        keys = ["enabled", "repository", "requested_ref", "commit"]
        if key == "vpnhide":
            keys.extend(["release_tag", "release_published_at"])
            exports["VPNHIDE_TAG"] = row["release_tag"]
        else:
            need(branch == row["requested_ref"], "Different branch " + key)
        result[key] = {k: row[k] for k in keys}
        exports[env] = deps.checked_sha(row["commit"])
    for key, (env, _) in deps.FIXED_REPOS.items():
        need(os.environ[env] == ref["fixed"][key]["commit"], "Changed fixed input " + key)
    need(os.environ["CLANG_GIT"] == ref["fixed"]["clang"]["prebuilts_commit"] and
         os.environ["CLANG_REV"] == ref["fixed"]["clang"]["revision"], "Unexpected Clang")
    exports["DODGE_AFDO_SHA256"] = spec["expected"]["autofdo"]["sha256"]
    prod.dump(w / "production-evidence/dodge-refresh.json", spec)
    prod.dump(w / "production-evidence/dynamic-resolved.json", result)
    os.environ.update(exports)
    deps.load_resolved(w, choice["inputs"])
    with Path(os.environ["GITHUB_ENV"]).open("a") as out:
        for name, value in exports.items():
            print(f"{name}={value}", file=out)
    print("R4.15 resolved dynamic snapshot:", json.dumps(result, sort_keys=True))


def required_mismatches(actual):
    return diff(REQUIRED, {k: actual.get(k) for k in REQUIRED})


def config_delta(cfg):
    name = BASE / "kernel.config"
    need(prod.digest(name) == "a8d13e760619965d81739706ea45e337f52d21435cd10ff9b2b34eb12d5b97ea",
         "Unexpected CI 343 config")
    actual = prod.config(cfg)
    return {"changes_from_343": diff(prod.config(name), actual),
            "required_mismatches": required_mismatches(actual),
            "sha256": prod.digest(cfg), "canonical_sha256": prod.canonical(actual)}


def preflight_data(w):
    c = prod.read_contract()
    choice = selection(w)
    out = w / "production-evidence"
    cfg = config_delta(w / "kout/.config")
    prod.dump(out / "config-delta.json", cfg)
    diagnostics = prod.source_diagnostics(c, w / "experiment-evidence")
    prod.dump(out / "source-diagnostics.json", diagnostics)
    checks = prod.preflight_checks(c, w, choice)
    need("exact_rc2_build_config" in checks, "Exact profile checks were not enabled")
    checks["dodge_required_config"] = not cfg["required_mismatches"]
    receipt = load(out / "source-merge.json")
    checks["dodge_source"] = (receipt["roots"] == dodge_merge.ROOTS and
                               receipt["lts_tree"] == dodge_merge.LTS_TREE and
                               receipt["source_tree"] == dodge_merge.FINAL_TREE and
                               receipt["local_commit"] == os.environ["KERNEL_SHA"])
    checks["dodge_series"] = load(out / "series.json") == load(dodge_series.MANIFEST)
    versions = load(out / "dependency-versions.json")
    spec = snapshot()
    need(load(out / "dodge-refresh.json") == spec, "Changed refresh receipt")
    check_snapshot(spec, versions["dynamic"])
    base = baseline()
    base["dynamic"] = spec["dynamic"]
    checks["dodge_dependency_commits"] = all(
        versions[group][k]["commit"] == item["commit"]
        for group in ("dynamic", "fixed") for k, item in base[group].items()
        if "commit" in item and k not in ("kernel", "anykernel3"))
    checks["dodge_afdo_bytes"] = (prod.digest(w / "kernel.afdo") ==
                                   spec["expected"]["autofdo"]["sha256"])
    identity = prod.evidence_identity(w)
    for name in ("dodge-refresh.json", "source-merge.json", "series.json", "base-files.jsonl.gz", "prepared-files.jsonl.gz",
                 "prepared-manifest.json", "susfs-patch.sha256", "susfs-context.json",
                 "susfs-dry-run.txt", "susfs-apply.txt"):
        identity[name] = prod.digest(out / name)
    return {"status": "DIAGNOSTIC_ONLY", "checks": checks, "profile": choice["profile"],
            "config": cfg, "identity": identity, "release_allowed": False}


def preflight(w):
    data = preflight_data(w)
    prod.dump(w / "production-evidence/preflight.json", data)
    # Keep the original result visible and fatal at final review. Only this known
    # incompatibility is allowed to proceed to collection of linked diagnostics.
    failed = [k for k, v in data["checks"].items() if v is not True and k != "exact_rc2_build_config"]
    need(not failed, "R2 pre-link failures " + str(failed))
    print("R2 diagnostic link only. RC2 config match:", data["checks"]["exact_rc2_build_config"])


def old_exports():
    data = lzma.decompress((BASE / "vmlinux.symvers.xz").read_bytes())
    c = prod.read_contract()
    need(hashlib.sha256(data).hexdigest() == c["symvers_raw_sha256"], "Wrong reference symvers")
    with tempfile.TemporaryDirectory() as work:
        ref = Path(work) / "vmlinux.symvers"
        ref.write_bytes(data)
        table = prod.symvers(ref)
    need(len(table) == c["export_count"] and prod.canonical(table) == c["symvers_canonical_sha256"],
         "Wrong canonical export table")
    return table


def rom_reports(w):
    sym = w / "kout/vmlinux.symvers"
    out = w / "production-evidence"
    table = prod.symvers(sym)
    kernel = rom.read_kernel(sym)
    prod.dump(out / "exports-delta.json", diff(old_exports(), table))
    data = rom.read_tables()
    checks = {}
    for tag in ("13.2", "13.1"):
        cmd = [sys.executable, str(DOC / "kmi/check_kmi.py"), str(sym), "--rom", tag]
        proc = sp.run(cmd, stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        print(proc.stdout, end="")
        (out / f"kmi-{tag}.txt").write_text(proc.stdout)
        release = data[tag]
        cases = {}
        for early in ([False, True] if tag == "13.2" else [False]):
            name = "vendor_boot" if early else "dlkm"
            row = rom.check(release, kernel, early)
            cases[name] = {k: sorted(v) if isinstance(v, set) else v for k, v in row.items()}
            need(row["n"] == (399 if early else 593), "Unexpected ROM inventory")
        expected = 1 if any(v["direct"] for v in cases.values()) else (
            2 if any(v["overlap"] for v in cases.values()) else 0)
        need(proc.returncode == expected, "KMI checker failed " + tag)
        prod.dump(out / f"kmi-{tag}.json", {"code": proc.returncode, "cases": cases})
        checks[tag] = proc.returncode
    zi = data["13.2"]["exports"]["zsmalloc.ko"]
    details = {"rom_codes": checks, "total": len(table),
               "legacy_only": {k: {"vmlinux": table.get(k), "providers_13_1":
                                   {m: f"0x{v[k]:08x}" for m, v in data["13.1"]["exports"].items() if k in v}}
                               for k in OLD_ONLY},
               "mandatory": {k: table.get(k) for k in NEW_EXPORTS},
               "zs_duplicates": sorted(set(zi) & table.keys()),
               "gpl_crc_ok": all(table.get(k) == [crc, "vmlinux", "EXPORT_SYMBOL_GPL"]
                                 for k, crc in NEW_EXPORTS.items())}
    prod.dump(out / "rom-review.json", details)
    return details


def zram_review(kout, table, release):
    """Keep the original inventory unchanged. Model exclusion only as a hypothesis."""
    pair = {"zram.ko", "zsmalloc.ko"}
    expected = {"kernel/mm/zsmalloc.ko", "kernel/drivers/block/zram/zram.ko"}
    report = {"status": "REVIEW_REQUIRED", "runtime_provider": None,
              "runtime_writeback": None, "release_allowed": False,
              "rom_37_zram_writeback": "y", "builtin_paths_ok": False}
    try:
        index = kout / "modules.builtin"
        paths = [line for line in index.read_text().splitlines() if Path(line).name in pair]
        report.update(builtin_paths=paths, builtin_paths_ok=len(paths) == 2 and set(paths) == expected)
    except (OSError, UnicodeError) as exc:
        report["index_error"] = str(exc)
    zs = release["exports"]["zsmalloc.ko"]
    report["zs_gpl_crc_ok"] = len(zs) == 11 and all(
        table.get(s) == [f"0x{v:08x}", "vmlinux", "EXPORT_SYMBOL_GPL"] for s, v in zs.items())
    report["early_swap_export_ok"] = table.get("si_swapinfo") == [
        "0xec13c83c", "vmlinux", "EXPORT_SYMBOL_GPL", "MINIDUMP"]
    kernel = {s: int(v[0], 16) for s, v in table.items()}
    row = rom.check(release, kernel)
    report["raw_overlap"] = sorted(row["overlap"])
    report["raw_expected_only"] = row["overlap"] == {(s, "zsmalloc.ko", True) for s in zs}
    rest = {m: v for m, v in release["imports"].items() if m not in pair}
    conditional = rom.check(dict(release, imports=rest), kernel)
    report["if_both_denied"] = {k: sorted(v) if isinstance(v, set) else v for k, v in conditional.items()}
    return report


def capture_modules(w):
    details = rom_reports(w)
    zram = zram_review(w / "kout", prod.symvers(w / "kout/vmlinux.symvers"), rom.read_tables()["13.2"])
    prod.dump(w / "production-evidence/zram-provider.json", zram)
    try:
        review = dodge_modules.analyze(w / "kout", w / prod.IMAGE,
                                      prod.symvers(w / "kout/vmlinux.symvers"), rom.read_tables()["13.2"])
    except (ValueError, KeyError, OSError) as exc:
        # A missing input must fail the linked gate without suppressing the BTF report.
        review = {"static_clear": False, "error": str(exc)}
        print("::error::Module evidence failed", exc)
    prod.dump(w / "production-evidence/module-review.json", review)
    return details, review


def layout_delta(layouts):
    c = prod.read_contract()
    names = (btf.REQUIRED | prod.LZ4_REQUIRED | btf.OPTIONAL) - set(c["missing_optional"])
    with (DOC / "evidence/abi/btf-typed.tsv").open() as f:
        ref = {r["name"]: r["canonical_sha_343"] for r in csv.DictReader(f, delimiter="\t")
               if r["name"] in names}
    need(len(ref) == len(names) == c["layout_count"], "Incomplete BTF reference")
    hashes = {k: prod.canonical(v[0]) if len(v) == 1 else [prod.canonical(x) for x in v]
              for k, v in layouts.items()}
    return {"reference_count": len(ref), "actual_count": len(layouts), "delta": diff(ref, hashes)}


def linked(w):
    c = prod.read_contract()
    out, evidence = w / "production-evidence", w / "experiment-evidence"
    current = preflight_data(w)
    checks = current["checks"].copy()
    checks["preflight_reproduced"] = current == load(out / "preflight.json")
    raw = prod.embedded_config(w / prod.IMAGE)
    (out / "embedded.config").write_bytes(raw)
    checks["dodge_required_ikconfig"] = not required_mismatches(prod.config(out / "embedded.config"))
    checks["embedded_config_byte_identical_to_build_config"] = raw == (w / "kout/.config").read_bytes()
    checks["exact_build_tools_files"] = prod.digest(w / "build-tools-files.sha256") == c["build_tools_manifest_sha256"]
    checks["recorded_clang_binary_hashes"] = prod.parse_source_manifest(w / "clang-binaries.sha256") == c["clang_files"]
    table = w / "kout/vmlinux.symvers"
    checks["valid_linked_export_table"] = bool(prod.symvers(table))
    details, modules = capture_modules(w)
    zram = load(out / "zram-provider.json")
    for field in ("builtin_paths_ok", "zs_gpl_crc_ok", "early_swap_export_ok", "raw_expected_only"):
        checks[field] = zram[field]
    checks["module_policy_and_dependencies"] = modules["static_clear"]
    checks["all_13_2_and_early"] = details["rom_codes"]["13.2"] == 0
    checks["tty_xhci_gpl_crc"] = details["gpl_crc_ok"]
    checks["unique_zsmalloc"] = not details["zs_duplicates"]
    checks["gki_headers"] = all((w / "kout/include/generated" / f"gki_module_{k}.h").is_file()
                                for k in ("protected_exports", "unprotected"))
    final = load(out / "dependency-versions-final.json")
    check_snapshot(snapshot(), final["dynamic"], linked=True)
    # This historical comparison remains visible and fatal on the new driver.
    checks["bakasu_343"] = (final["dynamic"]["bakasu"]["actual_driver_version_code"] ==
                            baseline()["dynamic"]["bakasu"]["actual_driver_version_code"])
    delta = layout_delta(load(evidence / "btf-layouts.json")["layouts"])
    prod.dump(out / "btf-delta.json", delta)
    checks["individual_layouts"] = not delta["delta"]
    checks.update(prod.exact_linked_checks(c, evidence, table))
    image_hash = prod.digest(w / prod.IMAGE)
    (out / "image.sha256").write_text(image_hash + "  " + prod.IMAGE + "\n")
    result = {"status": "REVIEW_REQUIRED", "release_allowed": False, "boot_tested": False,
              "reference_run": c["reviewed_run"], "image_sha256": image_hash,
              "actual_exports": details["total"], "checks": checks, "rom": details,
              "source_diagnostics": load(out / "source-diagnostics.json")}
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as f:
        f.write("\n### Dodge R2 · review required\n\n")
        f.write("No release. KMI codes (13.1 is advisory) " + str(details["rom_codes"]) + "\n\n")
        f.write("Failed checks " + str([k for k, v in checks.items() if not v]) + "\n")
    prod.finish(out / "linked-report.json", result)


if __name__ == "__main__":
    action, path = sys.argv[1:]
    {"pin": pin, "preflight": preflight, "rom": capture_modules, "linked": linked}[action](Path(path).resolve())
