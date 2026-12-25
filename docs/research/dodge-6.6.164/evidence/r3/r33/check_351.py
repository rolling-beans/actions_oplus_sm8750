#!/usr/bin/env python3
"""Replay the comparison from the #37 tables and retained candidate evidence."""
from collections import Counter
import csv
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "350"
DOC = HERE.parents[2]
sys.path.insert(0, str(DOC.parents[2] / ".github/scripts"))
import dodge_r33 as diag
import dodge_modules as dm
from compare_btf import MARKERS, MODULES


def check(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def compare(path, table, config):
    src = load(path / "source.json")
    raw = load(path / "split-btf.json")
    stock = diag.config(DOC / "evidence/abi/stock.config")
    dlkm, early = dm.rows("dlkm"), dm.rows("early")
    rel = dm.rom.read_tables()["13.2"]
    check(raw["modules"].keys() == dlkm.keys() == rel["imports"].keys(), "module set")
    check(digest("".join(f'{n} {r["sha256"]}\n' for n, r in sorted(dlkm.items())).encode()) == MODULES,
          "module digest")
    check(all(dlkm[n]["sha256"] == r["sha256"] for n, r in early.items()), "early copies")
    check(src["builtin_module_name_overlap"] == ["zram", "zsmalloc"], "providers")
    check(src["stock_config"] == digest((DOC / "evidence/abi/stock.config").read_bytes()), "stock")
    check(set(load(path / "source-uses.json")) ==
          {k for k, v in stock.items() if v not in ("m", "n") and v != config.get(k)}, "source scan")
    with (path / "stock-delta.tsv").open() as f:
        delta = Counter(r["change"] for r in csv.DictReader(f, delimiter="\t"))
    check([delta[n] for n in ("content", "mode", "stock-only")] ==
          [src["prepared"][n] for n in ("changed", "mode_only", "stock_only")], "source delta")
    with (path / "config.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    check(len(rows) == len({row["name"] for row in rows}), "duplicate config row")
    check({row["name"]: (row["stock"], row["candidate"]) for row in rows} ==
          {k: (v, config.get(k, "-")) for k, v in stock.items()
           if v == "m" or v != "n" and v != config.get(k)}, "all m and differing values")
    verified = {}
    for line in MARKERS:
        key, kind, n, *symbols = line.split()
        check(stock["CONFIG_" + key] == "m" and n + ".ko" in dlkm, key)
        marker = ["CONFIG_" + key, kind, n + ".ko", symbols]
        check(marker in raw["markers"], key)
        if kind != "feature":
            verified[marker[0]] = kind
    check(len(MARKERS) == len(raw["markers"]), "ELF markers")
    cases = Counter()
    wrapper = set()
    for row in rows:
        key, old, new = row["name"], row["stock"], row["candidate"]
        if old != "m":
            continue
        if row["matching_ko"] != "-":
            for ko in row["matching_ko"].split(","):
                check(ko in dlkm and dm.norm(ko) in row["direct_obj"].split(","), key)
            kind = "direct_candidate"
        elif new == "m":
            wrapper.add(key)
            kind = "menu_or_dependency"
        else:
            kind = verified.pop(key)
        cases[("unchanged/" if new == old else "changed/") + kind] += 1
    check(not verified and wrapper == {"CONFIG_6LOWPAN_NHC", "CONFIG_IEEE802154_DRIVERS",
                                      "CONFIG_PTP_1588_CLOCK_OPTIONAL", "CONFIG_USB_NET_DRIVERS"}, "mapping")
    groups = {"all": dlkm, "early": early,
              "early_closure": [k for k, r in early.items() if r["closure_normal"] == "1"]}
    for kind in ("system_dlkm", "vendor_dlkm"):
        groups[kind] = [k for k, r in dlkm.items() if r["partition"] == kind]
    split = {}
    for label, group in groups.items():
        data = [raw["modules"][n] for n in group]
        check(all(0 <= r[2] <= r[1] <= r[0] and bool(r[2]) == bool(r[3]) for r in data), label)
        split[label] = dict(count=len(group), inspected_names=sum(bool(r[0]) for r in data),
                            changed=sum(bool(r[1]) for r in data), invalid=sum(bool(r[2]) for r in data))
    layouts = raw["layouts"]["different"]
    mentions = {tag: sorted(n for n, row in raw["modules"].items() if tag in row[4]) for tag in layouts}
    old = rel["vmlinux_exports"]
    new = {n: int(r[0], 16) for n, r in table.items()}
    missing = old.keys() - new.keys()
    wrong = {n for n in old.keys() & new.keys() if old[n] != new[n]}
    users = {n: sorted(k for k, imports in rel["imports"].items() if n in imports)
             for n in sorted(wrong | missing)}
    check(not any(users.values()), "stock export delta consumed")
    api = {}
    for s in ("qti_battery_charger_get_prop", "qti_battery_charger_set_prop",
              "register_hboost_event_notifier", "unregister_hboost_event_notifier"):
        api[s] = {k: sorted(n for n, d in rel[k].items() if s in d) for k in ("exports", "imports")}
    required = "DM_SNAPSHOT DM_USER BLK_DEV_DM DM_DEFAULT_KEY DM_CRYPT DM_VERITY EROFS_FS F2FS_FS " \
               "F2FS_FS_COMPRESSION SWAP PREEMPT PM_SLEEP PSI ARM64_4K_PAGES SECURITY_SELINUX " \
               "NETFILTER_XT_TARGET_HL SND_USB_AUDIO USB_XHCI_HCD MODULE_SIG_PROTECT MODULE_ALLOW_BTF_MISMATCH"
    for key in required.split():
        name = "CONFIG_" + key
        check(config[name] == stock[name] == "y", name)
    check(config["CONFIG_HZ"] == stock["CONFIG_HZ"] == "250", "HZ")
    return dict(module_mapping=cases, unchanged_wrappers=sorted(wrapper), stock_builtins=required.split(),
                api=api, split=split, type_mentions=mentions,
                exports=dict(stock=len(old), candidate=len(new), added=len(new.keys() - old.keys()),
                             missing=sorted(missing), crc_differences={n: [hex(old[n]), hex(new[n])] for n in sorted(wrong)},
                             consumers=users),
                release_allowed=False, boot_tested=False, runtime_provider=None, runtime_writeback=None)


def replay():
    ci = load(HERE / "ci.json")
    run = ci["run"]
    check(run["id"] == 51726044923 and run["number"] == 351 and run["attempt"] == 1
          and run["event"] == "workflow_dispatch" and run["branch"] == "migration/dodge-6.6.164-r2"
          and run["head_sha"] == "ee7c5dc0565e3a2efefae32fe7ad728fa81e12f3", "run")
    check(run["conclusion"] == "failure" and
          [s["number"] for s in ci["job"]["steps"] if s["conclusion"] == "failure"] == [47], "CI result")
    index = ci["artifact"]["entries"]
    prev = load(OLD / "ci.json")["artifact"]["entries"]
    log = ci["log_extract"]
    check(ci["release_allowed"] is False and ci["boot_tested"] is False and len(index) == 90
          and log["test_counts"] == [13, 7, 13, 19, 24, 3, 14, 11, 5, 7, 32] and log["ok_no_skip"] == 11
          and log["archive_sha_in_log"] and log["genkey"] and log["susfs_kallsyms_linked_pass"]
          and log["fuzz"] == 0 and log["offsets"] == 206 and log["offsets_match_350"], "job summary")
    previous = load(OLD / "reports.json")
    check(set(r[0] for r in previous["source-merge.json"]["roots"].values()) <= set(log["fetch_head"]),
          "five original inputs")
    for n in ("production-evidence/source-merge.json", "production-evidence/selection.json",
              "production-evidence/dynamic-resolved.json", "experiment-evidence/btf-layouts.json",
              "production-evidence/susfs-apply.txt", "production-evidence/susfs-dry-run.txt",
              "clang-binaries.sha256", "build-tools-files.sha256",
              "experiment-evidence/lz4-kmi/linked-report.json", "experiment-evidence/zstd-kmi/linked-report.json"):
        check(index[n] == prev[n], n)
    for n in ("preflight.json", "dependency-versions.json", "dependency-versions-final.json"):
        check(digest((HERE / n).read_bytes()) == index["production-evidence/" + n]["sha256"], n)
    before = load(HERE / "preflight.json")
    check(len(before["checks"]) == 29 and before["checks"] == previous["preflight.json"]["checks"]
          and {k for k, v in before["checks"].items() if v is not True} == {"exact_rc2_build_config"}
          and len(before["identity"]) == 14 and before["release_allowed"] is False, "preflight")
    for k, v in before["identity"].items():
        n = {"dependency_versions": "dependency-versions.json", "dynamic_resolved": "dynamic-resolved.json"}.get(k, k)
        hits = [r for f, r in index.items() if f.partition("/")[2] == n]
        check(len(hits) == 1 and hits[0]["sha256"] == v, k)
    versions = load(HERE / "dependency-versions-final.json")
    ref = previous["dependency-versions-final.json"]
    check(versions["workflow_commit"] == run["head_sha"] and versions["dynamic"] == ref["dynamic"]
          and versions["fixed"]["clang"] == ref["fixed"]["clang"]
          and versions["fixed"]["ccache_ecs"]["binary_sha256"] == ci["version_evidence"]["ccache-binary.sha256"],
          "toolchain")
    for name, value in ci["version_evidence"].items():
        suffix = "/usr/local/bin/ccache" if name.startswith("ccache") else "/tmp/clang-r614150.tar.gz"
        check(digest(f"{value}  {suffix}\n".encode()) == index[name]["sha256"], name)
    check(not prev.keys() - index.keys(), "lost files")
    check(ci["comparison_350"]["changed"] == sorted(n for n, v in prev.items() if index[n] != v),
          "changed files")
    for n in ("trust-review.json", "diagnostic-review.json", "first-requests.json", "linked-report.json"):
        check(digest((HERE / n).read_bytes()) == index["production-evidence/" + n]["sha256"], n)
    for n in ("kout/.config", "production-evidence/embedded.config", "resolved-kernel.config",
              "kout/vmlinux.symvers", "kout/modules.builtin", "experiment-evidence/vmlinux.btf",
              "kout/include/generated/gki_module_protected_exports.h",
              "kout/include/generated/gki_module_unprotected.h",
              *("production-evidence/" + x for x in ("zram-provider.json", "module-review.json",
                "rom-review.json", "kmi-13.2.json", "kmi-13.1.json", "config-delta.json",
                "exports-delta.json", "btf-delta.json", "series.json", "susfs-context.json"))):
        check(index[n] == prev[n], "needs fresh analysis " + n)
    for n, h in load(HERE / "source.json")["inputs"].items():
        check(index["production-evidence/" + n]["sha256"] == h, n)
    check(load(HERE / "split-btf.json")["candidate"]["sha256"] ==
          index["experiment-evidence/vmlinux.btf"]["sha256"], "BTF identity")
    linked = load(HERE / "linked-report.json")
    review = load(HERE / "diagnostic-review.json")
    trust = load(HERE / "trust-review.json")
    check(review["head"] == run["head_sha"] and review["run"] == str(run["id"]), "CI binding")
    for r in (linked, review):
        check(r["release_allowed"] is False and r["boot_tested"] is False and
              r["status"] == "REVIEW_REQUIRED", "diagnostic only")
    check(review["runtime_provider"] is None and review["runtime_writeback"] is None, "no boot")
    check(not review["errors"] and len(review["diagnostic_checks"]) == 7
          and all(v is True for v in review["diagnostic_checks"].values()), "diagnostics")
    check(review["strict"] == diag.classify(linked["checks"], review["changes_since_350"], True)
          and not review["strict"]["unclassified"] and not review["strict"]["changed_checks"]
          and set(review["strict"]["strict_failed"]) == diag.OLD | diag.PAIR, "strict")
    check(review["image_sha256"] == linked["image_sha256"] == trust["image_sha256"]
          and trust["stock_der_sha256"] == diag.STOCK_DER and trust["stock_spki_sha256"] == diag.STOCK_SPKI
          and trust["source_sha256"] == diag.SOURCE and trust["release_allowed"] is False, "certificate binding")
    check(all(trust[k] is None for k in ("keys_loaded", "rom_key_trusted", "module_acceptance")), "runtime trust")
    certs = trust["certificates"]
    check(len(certs) == 1 and certs[0]["origin"] == "module" and certs[0]["reachable_by_list_parser"]
          and certs[0]["bytes"] + trust["module_padding"] == trust["module_region_size"] == trust["list_size"]
          and 0 <= trust["module_padding"] < 8 and not trust["unreachable_extra_bytes"], "DER list")
    check(certs[0]["der_sha256"] != diag.STOCK_DER and certs[0]["spki_sha256"] != diag.STOCK_SPKI
          and not trust["stock_der_in_list"] and not trust["stock_spki_in_list"], "key comparison")
    ota = diag.ref("preboot/ota.json")
    wake = load(HERE / "wake.json")
    check(wake["scan"] == {k: v["files_sha256"] for k, v in ota["scan"].items()}, "scanned files")
    for name, row in wake["files"].items():
        part = name.split(":")[0]
        check(set(row["operations"]) <= set(ota["partitions"][part]["checked_indices"]), name)
        if name in ota["selected"]:
            check(ota["selected"][name]["sha256"] == row["sha256"], name)
    recovery = (DOC / "R3.3-recovery.ru.md").read_text()
    for part in ("boot", "init_boot", "vendor_boot", "dtbo"):
        row = ota["partitions"][part]
        check(row["complete"] and row["sha256"] in recovery, "recovery " + part)
    with tempfile.TemporaryDirectory() as work:
        kout = Path(work)
        for src, name in (("kernel.config.xz", ".config"), ("vmlinux.symvers.xz", "vmlinux.symvers"),
                          ("modules.builtin", "modules.builtin"),
                          ("gki_module_protected_exports.h", "include/generated/gki_module_protected_exports.h"),
                          ("gki_module_unprotected.h", "include/generated/gki_module_unprotected.h")):
            data = (OLD / src).read_bytes()
            if src.endswith(".xz"):
                data = lzma.decompress(data)
            check(digest(data) == index["kout/" + name]["sha256"], name)
            (kout / name).parent.mkdir(exist_ok=True, parents=True)
            (kout / name).write_bytes(data)
        table = diag.symvers(kout / "vmlinux.symvers")
        config = diag.config(kout / ".config")
        check(not diag.gate.required_mismatches(config) and (kout / ".config").read_text().splitlines().count(
              "# CONFIG_ZRAM_WRITEBACK is not set") == 1, "profile")
        requests = diag.first_requests(kout, table)
        check(load(HERE / "first-requests.json") == json.loads(json.dumps(requests)), "first requests")
        check(compare(HERE, table, config) == load(HERE / "review.json"), "stock comparison")
    print("#351: 7 diagnostic checks, 5 strict failures retained, ROM comparison replayed. REVIEW_REQUIRED.")


if __name__ == "__main__":
    replay()
