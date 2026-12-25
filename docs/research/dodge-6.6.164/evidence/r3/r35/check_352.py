#!/usr/bin/env python3
"""Replay the retained evidence. No network, binary execution, build or connection to a device."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "r33"
sys.path.insert(0, str(PREV))
import check_351 as previous
from check_351 import check, digest, load, diag

REMOVED = {"wildkernels_patches/common/add_timeout_wakelocks_globally.patch",
           "wildkernels_patches/common/minimise_wakeup_time.patch"}
PM = ("kernel/power/wakelock.c", "kernel/time/alarmtimer.c")
PROD = "production-evidence/"


def verify_changes(rows, changes):
    check(set(changes) == set(PM), "unexpected paths in prepared tree")
    for path in PM:
        stock, before = rows[path]
        check(stock != before and changes[path] == [["100644", before], ["100644", stock]], path)


def verify_run(ci, old):
    run, job, art = ci["run"], ci["job"], ci["artifact"]
    check(run["number"] == 352 and run["id"] == 51745143456 and job["id"] == 159964953584
          and run["head_sha"] == "f58b61eaf535fa30f58082fc0c1a62616d30d325"
          and run["head_tree"] == "424fb723703a9d176c55dd9fbc6851e146fc5f48", "revision")
    for key in ("repo", "workflow", "workflow_id", "title", "branch", "attempt", "event"):
        check(run[key] == old["run"][key], key)
    check(art["name"] == "dodge-6.6.164-r2-diagnostics-" + str(run["id"]), "artifact")
    check(run["conclusion"] == job["conclusion"] == "failure" and
          [(s["number"], s["name"], s["conclusion"]) for s in job["steps"]] ==
          [(s["number"], s["name"], s["conclusion"]) for s in old["job"]["steps"]], "steps")
    log = ci["log_extract"]
    check(log["test_counts"] == [13, 7, 13, 19, 24, 3, 18, 11, 5, 7, 32] and
          log["ok_no_skip"] == 11 and log["failed_hunks"] == log["fuzz"] == 0, "tests or patches")
    check(log["warnings"]["match_351"] and log["config_reassignments"] == 29, "warnings")
    for key in ("offsets", "offsets_sha256", "fetch_head", "archive_sha_in_log", "afdo_and_thinlto_verified",
                "genkey", "susfs_kallsyms_linked_pass", "gate_error", "exit_codes"):
        check(log[key] == old["log_extract"][key], key)
    idx, ref = art["entries"], old["artifact"]["entries"]
    check(idx.keys() == ref.keys() and ci["comparison_351"] ==
          dict(changed=sorted(k for k in ref if idx[k] != ref[k]), removed=[], added=[]), "archive delta")
    return idx, ref


def verify_sources(idx, ref):
    raw = (HERE / "series-351.json").read_bytes()
    check(digest(raw) == ref[PROD + "series.json"]["sha256"], "series 351")
    series = [r for r in json.loads(raw) if r["path"] not in REMOVED]
    current = (json.dumps(series, indent=2, ensure_ascii=False) + "\n").encode()
    check(len(series) == 32 and sum(r["phase"] == "opt" for r in series) == 22 and
          digest(current) == idx[PROD + "series.json"]["sha256"], "series 352")
    pm = load(HERE.parent / "r34/pm.json")["sources_37_351"]
    delta = load(HERE / "changes.json")
    verify_changes(pm, delta)
    for result in load(HERE / "offline.json").values():
        check(result["delta"] == {p: [before[1], after[1]] for p, (before, after) in delta.items()},
              "local vs CI")
    old, src = load(PREV / "source.json"), load(HERE / "source.json")
    for tag in ("base", "base_rows", "source_rows", "prepared_rows", "builtin_module_name_overlap",
                "stock_tree", "stock_config", "enabled", "dlkm_names", "builtin_names"):
        check(old[tag] == src[tag], tag)
    check(src["prepared"] == dict(old["prepared"], same=old["prepared"]["same"] + 2,
                                  changed=old["prepared"]["changed"] - 2), "ROM file counts")
    for p, row in old["tracked"].items():
        if p in PM:
            row[2:] = [pm[p][0], True]
    check(old["tracked"] == src["tracked"], "selected paths")
    for n, h in src["inputs"].items():
        check(idx[PROD + n]["sha256"] == h, n)
    audit = load(HERE / "syscall.json")
    check([audit["source_sha256"], audit["candidate_sha256"]] == pm["kernel/bpf/syscall.c"]
          and len(audit["insertions"]) == 3, "BPF source comparison")
    zram = load(HERE / "zram.json")
    check(zram["config_sha256"] == idx["kout/.config"]["sha256"] and
          zram["btf"]["sha256"] == idx["experiment-evidence/vmlinux.btf"]["sha256"], "zram binding")
    check(all(zram["runtime_" + key] is None for key in ("provider", "writeback", "crypto", "swap")),
          "driver not observed")


def verify_ci_reports(ci, idx, ref):
    for name in ("source-merge.json", "selection.json", "dynamic-resolved.json", "base-files.jsonl.gz",
                 "susfs-apply.txt", "susfs-dry-run.txt", "susfs-context.json", "susfs-patch.sha256",
                 "embedded.config", "config-delta.json", "exports-delta.json", "btf-delta.json",
                 "zram-provider.json", "kmi-13.2.json", "kmi-13.1.json", "module-review.json",
                 "rom-review.json", "first-requests.json"):
        check(idx[PROD + name] == ref[PROD + name], name)
    for name in ("kout/.config", "resolved-kernel.config", "kout/vmlinux.symvers", "kout/modules.builtin",
                 "kout/include/generated/gki_module_protected_exports.h", "kout/include/generated/gki_module_unprotected.h",
                 "experiment-evidence/lz4-kmi/linked-report.json", "experiment-evidence/zstd-kmi/linked-report.json",
                 "experiment-evidence/btf-layouts.json", "clang-binaries.sha256", "build-tools-files.sha256"):
        check(idx[name] == ref[name], name)
    for name in ("preflight.json", "dependency-versions.json", "dependency-versions-final.json",
                 "prepared-manifest.json", "trust-review.json", "linked-report.json", "diagnostic-review.json"):
        check(digest((HERE / name).read_bytes()) == idx[PROD + name]["sha256"], name)
    sym = HERE / "susfs-kallsyms-linked.json"
    check(digest(sym.read_bytes()) == idx["experiment-evidence/" + sym.name]["sha256"] and
          load(sym)["linked_kallsyms"] == load(sym)["system_map"] ==
          {"g": 2, "g_watch": 0, "get_user_arg_ptr": 2}, "SUSFS linked symbols")
    pre = load(HERE / "preflight.json")
    check(pre["checks"] == load(PREV / "preflight.json")["checks"] and
          len(pre["identity"]) == 14 and pre["release_allowed"] is False, "preflight")
    for key, value in pre["identity"].items():
        name = {"dependency_versions": "dependency-versions.json",
                "dynamic_resolved": "dynamic-resolved.json"}.get(key, key)
        check([v["sha256"] for n, v in idx.items() if n.partition("/")[2] == name] == [value], key)
    for name in ("dependency-versions.json", "dependency-versions-final.json"):
        before, now = load(PREV / name), load(HERE / name)
        check(now["dynamic"] == before["dynamic"] and now["workflow_commit"] == ci["run"]["head_sha"], name)
        for key in ("binary_sha256", "version"):
            before["fixed"]["ccache_ecs"][key] = now["fixed"]["ccache_ecs"][key]
        check(now["fixed"] == before["fixed"], "pins")
    check(now["fixed"]["ccache_ecs"]["binary_sha256"] == ci["version_evidence"]["ccache-binary.sha256"],
          "ccache binary")
    for name, value in ci["version_evidence"].items():
        suffix = "/usr/local/bin/ccache" if name.startswith("ccache") else "/tmp/clang-r614150.tar.gz"
        check(digest(f"{value}  {suffix}\n".encode()) == idx[name]["sha256"], name)
    report = load(HERE / "linked-report.json")
    review = load(HERE / "diagnostic-review.json")
    trust = load(HERE / "trust-review.json")
    for item in (ci, report, review):
        check(item["status"] == "REVIEW_REQUIRED" and item["release_allowed"] is False and
              item["boot_tested"] is False, "release forbidden")
    check(report["checks"] == load(PREV / "linked-report.json")["checks"] and
          review["strict"] == diag.classify(report["checks"], review["changes_since_350"], True) and
          set(review["strict"]["strict_failed"]) == diag.OLD | diag.PAIR, "strict gate")
    check(review["head"] == ci["run"]["head_sha"] and review["run"] == str(ci["run"]["id"]) and
          review["runtime_provider"] is None and review["runtime_writeback"] is None, "CI scope")
    check(not review["errors"] and review["diagnostic_checks"] ==
          load(PREV / "diagnostic-review.json")["diagnostic_checks"], "post-link")
    check(trust["image_sha256"] == report["image_sha256"] == review["image_sha256"] and
          trust["stock_spki_sha256"] == diag.STOCK_SPKI and trust["stock_der_sha256"] == diag.STOCK_DER
          and not trust["stock_spki_in_list"] and not trust["stock_der_in_list"]
          and trust["source_sha256"] == diag.SOURCE and trust["release_allowed"] is False, "built-in list")
    cert, = trust["certificates"]
    check(cert["reachable_by_list_parser"] and cert["spki_sha256"] not in
          {diag.STOCK_SPKI, load(PREV / "trust-review.json")["certificates"][0]["spki_sha256"]}
          and cert["origin"] == "module" and 0 <= trust["module_padding"] < 8 and
          cert["bytes"] + trust["module_padding"] == trust["module_region_size"] == trust["list_size"]
          and not trust["unreachable_extra_bytes"], "certificate")
    check(all(trust[k] is None for k in ("keys_loaded", "rom_key_trusted", "module_acceptance")), "trust")


def replay():
    previous.replay()
    ci = load(HERE / "ci.json")
    idx, ref = verify_run(ci, load(PREV / "ci.json"))
    verify_sources(idx, ref)
    verify_ci_reports(ci, idx, ref)
    check(idx["experiment-evidence/vmlinux.btf"] == ref["experiment-evidence/vmlinux.btf"], "BTF base")
    print("#352: two PM sources restored, strict failures retained. REVIEW_REQUIRED, release_allowed=false.")


if __name__ == "__main__":
    replay()
