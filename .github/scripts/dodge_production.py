#!/usr/bin/env python3
"""Dodge .164 admission based on #356. Dynamic sources, fixed kernel ABI and ROM."""
import json
import os
from pathlib import Path
import sys

import dependency_versions as deps
import production_refresh as prod
import dodge_merge
import dodge_modules as dm
import dodge_series
import dodge_trust
import dodge_zram

PROFILE = "DODGE_164_356"
REFERENCE = Path(__file__).with_name("dodge-356.json")
REFERENCE_SHA = "8104750374c2c4c5be8263bcf53c5d4da1f22a067f3915902d74e81afc60d291"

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
BBG_BLOCK_BOOT BBG_BLOCK_RECOVERY
HZ_100 HZ_300 HZ_1000 MODULE_SIG_FORCE MODULE_ALLOW_MISSING_NAMESPACE_IMPORTS
TRIM_UNUSED_KSYMS CFS_BANDWIDTH CGROUP_PIDS ZSWAP CMDLINE_FORCE ZRAM_WRITEBACK
""".split(), "n"))
REQUIRED["CMDLINE"] = '"console=ttynull stack_depot_disable=on cgroup_disable=pressure kasan.stacktrace=off kvm-arm.mode=protected bootconfig ioremap_guard module_blacklist=zram,zsmalloc"'
REQUIRED = {"CONFIG_" + k: v for k, v in REQUIRED.items()}
NEW_EXPORTS = {"tty_port_tty_vhangup": "0x36ff3bc9",
               "xhci_portsc_readl": "0xeeaa1680", "xhci_portsc_writel": "0x42986242"}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def load(path):
    return json.loads(path.read_text())


def zram_review(kout, table, release):
    """Retain the raw inventory and build a second model with both ROM providers excluded."""
    pair = {"zram.ko", "zsmalloc.ko"}
    expected = {"kernel/mm/zsmalloc.ko", "kernel/drivers/block/zram/zram.ko"}
    report = {"scope": "static", "runtime_provider": None,
              "runtime_writeback": None,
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
    row = dm.rom.check(release, kernel)
    report["raw_overlap"] = sorted(row["overlap"])
    report["raw_expected_only"] = row["overlap"] == {(s, "zsmalloc.ko", True) for s in zs}
    rest = {m: v for m, v in release["imports"].items() if m not in pair}
    conditional = dm.rom.check(dict(release, imports=rest), kernel)
    report["if_both_denied"] = {k: sorted(v) if isinstance(v, set) else v for k, v in conditional.items()}
    return report


def reference():
    need(prod.digest(REFERENCE) == REFERENCE_SHA, "reference #356 changed")
    return load(REFERENCE)


def build_reference():
    # Keep the #356 baseline immutable. Only BBG_BLOCK_RECOVERY changes from y to n.
    return reference() | {
        "config_raw_sha256": "ab0489527afa06f6dd6bd61351465f8e50c382f34dbc09465fc6fe0cb1767766",
        "config_canonical_sha256": "ea23b4a40aef16ebfed0d80d156d33e4301fcf2d352199d3d9e2e03857f258d0",
    }


def contract(ref):
    # Reuse the production toolchain, object CRCs, genksyms and selected BTF contract.
    # Never admit the previous kernel's optional config transition on this path.
    c = prod.read_contract()
    for key in ("config_raw_sha256", "config_canonical_sha256", "symvers_raw_sha256",
                "symvers_canonical_sha256", "export_count"):
        c[key] = ref[key]
    return c


def select(w):
    out = w / "production-evidence"
    inputs = json.loads(os.environ["BUILD_INPUTS_JSON"])
    choice = prod.select_inputs(prod.read_contract(), inputs)
    need(choice["reviewed_default"],
         "Dodge 6.6.164 requires the tested kernel options. For other options use the explicit 6.6.144 workflow. Changed: "
         + str(choice["kernel_input_differences"]))
    choice["profile"] = PROFILE
    prod.dump(out / "selection.json", choice)
    with Path(os.environ["GITHUB_ENV"]).open("a") as f:
        f.write("REVIEWED_DEFAULT=true\n")


def exact_config(path, ref):
    cfg = prod.config(path)
    return (prod.digest(path) == ref["config_raw_sha256"] and
            prod.canonical(cfg) == ref["config_canonical_sha256"] and
            all(cfg.get(k) == v for k, v in REQUIRED.items()))


def preflight_data(w):
    ref = build_reference()
    out, evidence = w / "production-evidence", w / "experiment-evidence"
    c = contract(ref)
    choice = prod.select_inputs(c, json.loads(os.environ["BUILD_INPUTS_JSON"]))
    need(choice["reviewed_default"] and os.environ["REVIEWED_DEFAULT"] == "true", "unreviewed inputs")
    choice["profile"] = PROFILE
    need(choice == load(out / "selection.json"), "selection changed")
    checks = prod.preflight_checks(c, w, choice)
    checks["exact_recovery_config"] = checks.pop("exact_rc2_build_config") and exact_config(w / "kout/.config", ref)
    merge = load(out / "source-merge.json")
    checks["source_base"] = (merge["roots"] == dodge_merge.ROOTS and
                             merge["source_tree"] == dodge_merge.FINAL_TREE and
                             merge["lts_tree"] == dodge_merge.LTS_TREE and
                             merge["base_manifest"] == ref["base_manifest"] and
                             merge["local_commit"] == os.environ["KERNEL_SHA"] == ref["kernel"])
    checks["series"] = (prod.digest(dodge_series.MANIFEST) == ref["series_sha256"] and
                        load(out / "series.json") == load(dodge_series.MANIFEST))
    root = w / "kernel_workspace/common"
    checks["provider_cmdline_icc_sources"] = all(prod.digest(root / path) == value
                                                  for path, value in ref["sources"].items())
    record = load(out / "dependency-versions.json")
    checks["workflow"] = record["workflow_commit"] == os.environ["GITHUB_SHA"]
    fixed = record["fixed"]
    checks["fixed_inputs"] = set(fixed) == set(ref["fixed"]) and all(
        fixed[name].get(k) == val for name, row in ref["fixed"].items() for k, val in row.items())
    checks["six_resolved"] = set(record["dynamic"]) == set(deps.DYNAMIC) and all(
        item["enabled"] is True for item in record["dynamic"].values())
    identity = prod.evidence_identity(w)
    for name in ("source-merge.json", "series.json", "base-files.jsonl.gz", "prepared-files.jsonl.gz",
                 "prepared-manifest.json", "susfs-patch.sha256", "susfs-context.json",
                 "susfs-dry-run.txt", "susfs-apply.txt", "selection.json"):
        identity[name] = prod.digest(out / name)
    prod.dump(out / "source-diagnostics.json", prod.source_diagnostics(c, evidence))
    return dict(status="PREFLIGHT_PASS" if all(checks.values()) else "FAIL",
                profile=PROFILE, checks=checks, identity=identity)


def preflight(w):
    prod.finish(w / "production-evidence/preflight.json", preflight_data(w))


def clear(row, count, overlap=False):
    return row["n"] == count and not any(row[k] for k in ("missing", "wrong", "direct", "indirect")) and (
        overlap or not row["overlap"])


def module_checks(raw, early, zram, report, requests, table):
    zs = dm.rom.read_tables()["13.2"]["exports"]["zsmalloc.ko"]
    expected = sorted([["zsmalloc.ko", name, crc, crc] for name, crc in zs.items()])
    collisions = report["dlkm"]["kernel_module_export_collisions"]
    rows = (report["dlkm"], report["vendor_boot"])
    clean_policy = {key: {"restricted_exports": [], "restricted_imports": []}
                    for key in ("system_trusted", "no_rom_key")}
    return {
        "raw_593": clear(raw, 593, overlap=True) and len(zs) == 11 and
                   sorted(map(list, raw["overlap"])) == sorted([s, "zsmalloc.ko", True] for s in zs),
        "only_expected_11": sorted(collisions) == expected and not report["vendor_boot"]["kernel_module_export_collisions"],
        "effective_591": clear(zram["if_both_denied"], 591),
        "early_399": clear(early, 399),
        "builtin_pair": all(zram[k] is True for k in ("builtin_paths_ok", "zs_gpl_crc_ok",
                                                       "early_swap_export_ok", "raw_expected_only")),
        "tty_xhci": all(table.get(k) == [v, "vmlinux", "EXPORT_SYMBOL_GPL"] for k, v in NEW_EXPORTS.items()),
        "module_policy": report["conditional_gki_denials"] == clean_policy,
        "module_closures": not any(row[k] for row in rows for k in (
            "closure_direct_failed", "closure_indirect_failed", "missing_namespaces")),
        "synchronous_requests": set(requests) == {"6lowpan.ko", "msm_sysstats.ko"} and all(
            row["static_clear_both_hypotheses"] is True for row in requests.values()),
    }


def rom(w):
    kout, out = w / "kout", w / "production-evidence"
    table = prod.symvers(kout / "vmlinux.symvers")
    release = dm.rom.read_tables()["13.2"]
    kernel = {name: int(v[0], 16) for name, v in table.items()}
    raw, early = (dm.rom.check(release, kernel, flag) for flag in (False, True))
    zram = zram_review(kout, table, release)
    modules = dm.analyze(kout, w / prod.IMAGE, table, release)
    requests = dodge_trust.first_requests(kout, table)
    checks = module_checks(raw, early, zram, modules, requests, table)
    for key, value in (("module-review", modules), ("first-requests", requests),
                       ("zram-provider", zram), ("kmi-13.2", {"dlkm":raw, "vendor_boot":early})):
        prod.dump(out / (key + ".json"), json.loads(json.dumps(value, default=sorted)))
    return checks


def drivers(image, modinfo, versions):
    dynamic = versions["dynamic"]
    value = deps.bakasu_driver_version(versions["kbuild_version_lines"])
    nm = dynamic["nomount"]["source_driver_version"]
    bak = dynamic["bakasu"]
    return (int(value) == bak["actual_driver_version_code"] and
            image.count(("v" + value + "-" + bak["commit"][:8]).encode()) == 1 and
            modinfo.split(b"\0").count(("nomount.version=" + nm).encode()) == 1 and
            image.count(nm.encode() + b"\0") == 1)


def linked_checks(w):
    ref = build_reference()
    c = contract(ref)
    kout, ev, out = w / "kout", w / "experiment-evidence", w / "production-evidence"
    table = kout / "vmlinux.symvers"
    checks = prod.exact_linked_checks(c, ev, table)
    checks["exact_356_exports"] = checks.pop("exact_rc2_linked_exports")
    checks["selected_btf"] = checks.pop("exact_rc2_selected_btf")
    checks.update(rom(w))
    checks["build_tools"] = prod.digest(w / "build-tools-files.sha256") == c["build_tools_manifest_sha256"]
    checks["clang_binaries"] = prod.parse_source_manifest(w / "clang-binaries.sha256") == c["clang_files"]
    image = w / prod.IMAGE
    raw = prod.embedded_config(image)
    (out / "embedded.config").write_bytes(raw)
    checks["ikconfig"] = raw == (kout / ".config").read_bytes() and exact_config(out / "embedded.config", ref)
    btf = (ev / "vmlinux.btf").read_bytes()
    z = dodge_zram.inspect(btf)
    prod.dump(out / "zram-btf.json", z)
    checks["zram_types"] = {k:v for k,v in z.items() if k not in ("sha256","init_stubs")} == ref["zram_btf"]
    data = image.read_bytes()
    versions = load(out / "dependency-versions-final.json")
    checks["drivers"] = drivers(data, (kout / "modules.builtin.modinfo").read_bytes(), versions)
    checks["btf_in_image"] = data.count(btf) == 1
    checks["complete_cmdline"] = data.count(REQUIRED["CONFIG_CMDLINE"].strip('"').encode()+b"\0") == 2
    checks["arm64_image"] = data[56:60] == b"ARM\x64" and len(data) + 4096 + 69632 <= 100663296
    checks["release_string"] = (kout / "include/config/kernel.release").read_text().strip() == "6.6.164-palaziks-ShiftPorts"
    return checks


def linked(w):
    out = w / "production-evidence"
    pre = preflight_data(w)
    checks = pre["checks"].copy()
    checks["preflight_reproduced"] = pre == load(out / "preflight.json")
    checks.update(linked_checks(w))
    trust = dodge_trust.trust(w)
    prod.dump(out / "trust-review.json", trust)
    digest = prod.digest(w / prod.IMAGE)
    checks["linked_certificates"] = (trust["image_sha256"] == digest and not trust["unreachable_extra_bytes"])
    result = dict(status="PASS_DODGE_164_356" if all(checks.values()) else "FAIL",
                  profile=PROFILE, checks=checks, image_sha256=digest, boot_tested=False,
                  reference_run=reference()["run"], actual_exports=len(prod.symvers(w / "kout/vmlinux.symvers")),
                  source_diagnostics=load(out / "source-diagnostics.json"))
    prod.finish(out / "linked-report.json", result)
    (out / "image.sha256").write_text(digest + "  " + prod.IMAGE + "\n")


if __name__ == "__main__":
    action, path = sys.argv[1:]
    {"select": select, "preflight": preflight, "linked": linked}[action](Path(path).resolve())
