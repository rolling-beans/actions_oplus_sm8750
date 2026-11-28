#!/usr/bin/env python3
"""Compare object-level VPNHide genksyms evidence, without loading modules.

Input layout: LABEL/effective.config, LABEL/path/.file.o.cmd and
LABEL/path/file.symtypes, with LABEL in baseline, original, lean.
The .symtypes grammar follows scripts/genksyms/genksyms.c in the pinned
7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b kernel (print_list / flag_dump_types).
The six known affected translation units are mandatory. Other supplied objects
are included, including VPNHide's new exports when its implementation is built.
"""

from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import sys

LABELS = ("baseline", "original", "lean")
TARGETS = (
    "kernel/bpf/syscall",
    "net/core/dev_ioctl",
    "net/core/fib_rules",
    "net/ipv4/devinet",
    "net/ipv4/ip_sockglue",
    "net/sched/sch_api",
)
EXPECTED_CHANGED = frozenset("""
__ip_dev_find __qdisc_calculate_pkt_len
bpf_link_get_from_fd bpf_link_inc_not_zero bpf_link_put
bpf_map_get bpf_map_inc bpf_map_inc_not_zero bpf_map_inc_with_uref bpf_map_put
bpf_prog_add bpf_prog_get_type_dev bpf_prog_inc bpf_prog_inc_not_zero bpf_prog_put bpf_prog_sub
dev_load fib_default_rule_add fib_nl_delrule fib_nl_newrule fib_rule_matchall
fib_rules_dump fib_rules_lookup fib_rules_register fib_rules_seq_read fib_rules_unregister
generic_hwtstamp_get_lower generic_hwtstamp_set_lower
in_dev_finish_destroy inet_confirm_addr inet_select_addr inetdev_by_index
ip_cmsg_recv_offset ip_getsockopt ip_icmp_error ip_setsockopt
ip_sock_set_freebind ip_sock_set_mtu_discover ip_sock_set_pktinfo ip_sock_set_recverr ip_sock_set_tos
qdisc_class_hash_grow qdisc_hash_add qdisc_hash_del qdisc_offload_dump_helper
qdisc_offload_graft_helper qdisc_offload_query_caps qdisc_tree_reduce_backlog
qdisc_watchdog_cancel qdisc_watchdog_init qdisc_watchdog_init_clockid
qdisc_watchdog_schedule_range_ns register_qdisc unregister_qdisc
""".split())
HISTORICAL_PAIRS = {
    "register_qdisc": ("0xe3472da5", "0xda2049d2"),
    "unregister_qdisc": ("0xa8e4af42", "0xd16b1f4a"),
    "generic_hwtstamp_get_lower": ("0x35b07e68", "0x3d8a971a"),
    "generic_hwtstamp_set_lower": ("0xd59ad056", "0x4e231926"),
    "dev_load": ("0xb990ab45", "0xb0c34851"),
    "__ip_dev_find": ("0x2ddef6ce", "0x58e98057"),
}
SYMVER_RE = re.compile(r"^#SYMVER\s+(\S+)\s+(0x[0-9a-fA-F]+)\s*$")
TYPE_KEY_RE = re.compile(r"^(?:[tsueE]#)?[A-Za-z_][A-Za-z_0-9.]*$")
TYPE_REF_RE = re.compile(r"(?<![A-Za-z_0-9#])[tsueE]#[A-Za-z_][A-Za-z_0-9.]*")


def parse_config(text: str) -> dict[str, str]:
    result = {}
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
        elif re.fullmatch(r"# CONFIG_[A-Za-z_0-9]+ is not set", line):
            key, value = line.split()[1], "n"
        else:
            continue
        if key in result and result[key] != value:
            raise ValueError(f"conflicting config records for {key}")
        result[key] = value
    if not result:
        raise ValueError("no Kconfig selections found")
    return result


def parse_symvers(text: str) -> dict[str, str]:
    result = {}
    for line in text.splitlines():
        if not line.startswith("#SYMVER"):
            continue
        match = SYMVER_RE.fullmatch(line)
        if not match:
            raise ValueError(f"malformed #SYMVER record: {line}")
        name, value = match.groups()
        integer = int(value, 16)
        if not 0 <= integer <= 0xFFFFFFFF:
            raise ValueError(f"CRC outside 32 bits: {name}")
        crc = f"0x{integer:08x}"
        if name in result and result[name] != crc:
            raise ValueError(f"conflicting CRC records for {name}")
        result[name] = crc
    return result


def parse_symtypes(text: str) -> dict[str, str]:
    result = {}
    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        override = line.startswith("override ")
        if override:
            line = line[len("override "):]
        fields = line.split(None, 1)
        if len(fields) != 2 or not TYPE_KEY_RE.fullmatch(fields[0]):
            raise ValueError(f"malformed symtypes record at line {line_number}")
        key, definition = fields
        # Preserve token order; whitespace is only a dump-format detail.
        definition = ("override " if override else "") + " ".join(definition.split())
        if key in result and result[key] != definition:
            raise ValueError(f"conflicting symtypes definitions for {key}")
        result[key] = definition
    if not result:
        raise ValueError("empty symtypes table")
    return result


def compare_maps(before: dict, after: dict) -> dict:
    common = before.keys() & after.keys()
    return {
        "common_count": len(common),
        "changed": {key: {"before": before[key], "after": after[key]}
                    for key in sorted(common) if before[key] != after[key]},
        "added": {key: after[key] for key in sorted(after.keys() - before.keys())},
        "removed": {key: before[key] for key in sorted(before.keys() - after.keys())},
    }


def dependency_paths(table: dict[str, str], root: str) -> dict[str, list[str]]:
    """Shortest paths in the dumped genksyms graph, including dangling refs."""
    if root not in table:
        return {}
    result = {root: [root]}
    queue = deque([root])
    while queue:
        key = queue.popleft()
        for child in sorted(set(TYPE_REF_RE.findall(table.get(key, "")))):
            if child not in result:
                result[child] = result[key] + [child]
                queue.append(child)
    return result


def type_comparison(before: dict, after: dict, changed_exports: set[str]) -> dict:
    comparison = compare_maps(before, after)
    changed_keys = set(comparison["changed"])
    traces = {}
    for symbol in sorted(changed_exports):
        paths_before = dependency_paths(before, symbol)
        paths_after = dependency_paths(after, symbol)
        reachable = changed_keys & (paths_before.keys() | paths_after.keys())
        traces[symbol] = {
            "root_present_before": symbol in before,
            "root_present_after": symbol in after,
            "changed_definition_paths": {
                key: {"before": paths_before.get(key), "after": paths_after.get(key)}
                for key in sorted(reachable)
            },
            "reachable_new_keys": sorted(set(comparison["added"]) & paths_after.keys()),
            "reachable_removed_keys": sorted(set(comparison["removed"]) & paths_before.keys()),
        }
    return {
        "common_definition_changes": comparison["changed"],
        "added_keys": sorted(comparison["added"]),
        "removed_keys": sorted(comparison["removed"]),
        "export_dependency_paths": traces,
    }


def collect(evidence: Path) -> tuple[dict, list[str], dict]:
    data, errors, hashes = {}, [], {}
    for label in LABELS:
        records = {"config": {}, "exports": {}, "objects": {}}
        data[label] = records
        config_path = evidence / label / "effective.config"
        try:
            content = config_path.read_bytes()
            hashes[str(config_path.relative_to(evidence))] = hashlib.sha256(content).hexdigest()
            records["config"] = parse_config(content.decode())
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{label}/effective.config: {exc}")
        discovered = {str(path.parent.relative_to(evidence / label) / path.name[1:-6])
                      for path in (evidence / label).rglob(".*.o.cmd")}
        for target in sorted(set(TARGETS) | discovered):
            stem = Path(target)
            cmd_path = evidence / label / stem.parent / f".{stem.name}.o.cmd"
            types_path = evidence / label / f"{target}.symtypes"
            obj = {"exports": {}, "types": {}}
            records["objects"][target] = obj
            for path, key, parser in ((cmd_path, "exports", parse_symvers),
                                      (types_path, "types", parse_symtypes)):
                if key == "types" and not obj["exports"] and not path.exists():
                    continue
                try:
                    content = path.read_bytes()
                    hashes[str(path.relative_to(evidence))] = hashlib.sha256(content).hexdigest()
                    if key == "types" and not obj["exports"] and not content.strip():
                        obj[key] = {}
                    else:
                        obj[key] = parser(content.decode())
                except (OSError, UnicodeError, ValueError) as exc:
                    errors.append(f"{path.relative_to(evidence)}: {exc}")
            if target in TARGETS and not obj["exports"]:
                errors.append(f"{label}/{target}: mandatory affected object has no exported CRCs")
            obj["files"] = {"cmd": str(cmd_path.relative_to(evidence)),
                            "symtypes": str(types_path.relative_to(evidence)) if types_path.exists() else None}
            for symbol, crc in obj["exports"].items():
                previous = records["exports"].get(symbol)
                if previous is not None and previous != crc:
                    errors.append(f"{label}: conflicting cross-object CRC for {symbol}")
                records["exports"][symbol] = crc
            missing_roots = obj["exports"].keys() - obj["types"].keys()
            if missing_roots:
                errors.append(f"{label}/{target}: exported roots absent from symtypes: "
                              + ", ".join(sorted(missing_roots)))
    return data, errors, hashes


def analyze(evidence: Path, expected: dict | None = None,
            expected_new_exports: int | None = None) -> tuple[dict, dict]:
    data, errors, hashes = collect(evidence)
    baseline, original, lean = (data[label] for label in LABELS)
    comparisons, type_differences = {}, {}
    for before_label, label in (("baseline", "original"), ("baseline", "lean"), ("original", "lean")):
        before = data[before_label]
        comparison_key = f"{before_label}_to_{label}"
        comparisons[comparison_key] = compare_maps(before["exports"], data[label]["exports"])
        type_differences[comparison_key] = {}
        for target in sorted(before["objects"].keys() | data[label]["objects"].keys()):
            old = before["objects"].get(target, {"exports": {}, "types": {}})
            new = data[label]["objects"].get(target, {"exports": {}, "types": {}})
            changes = compare_maps(old["exports"], new["exports"])
            type_differences[comparison_key][target] = type_comparison(
                old["types"], new["types"], set(changes["changed"]))
    config_differences = {label: compare_maps(baseline["config"], data[label]["config"])
                          for label in ("original", "lean")}
    same_config = bool(baseline["config"]) and all(
        baseline["config"] == data[label]["config"] for label in ("original", "lean"))
    pairs = []
    for symbol, (expected_b, expected_d) in sorted(HISTORICAL_PAIRS.items()):
        actual_b, actual_d = baseline["exports"].get(symbol), original["exports"].get(symbol)
        pairs.append({"symbol": symbol, "historical_baseline": expected_b,
                      "historical_original": expected_d, "baseline": actual_b,
                      "original": actual_d, "lean": lean["exports"].get(symbol),
                      "reproduced": actual_b == expected_b and actual_d == expected_d})
    observed_changed = set(comparisons["baseline_to_original"]["changed"])
    expected_drift = observed_changed == EXPECTED_CHANGED
    lean_comparison = comparisons["baseline_to_lean"]
    restored = bool(baseline["exports"]) and not lean_comparison["changed"] and not lean_comparison["removed"]
    same_export_sets = original["exports"].keys() == lean["exports"].keys()
    added_original = comparisons["baseline_to_original"]["added"]
    added_lean = comparisons["baseline_to_lean"]["added"]
    new_export_comparison = compare_maps(added_original, added_lean)
    stable_new_exports = added_original == added_lean
    gates = {
        "evidence_complete": not errors,
        "same_effective_config": same_config,
        "vpn_hide_enabled": all(data[label]["config"].get("CONFIG_VPNHIDE") == "y" for label in LABELS),
        "modversions_enabled": all(data[label]["config"].get("CONFIG_MODVERSIONS") == "y" for label in LABELS),
        "parser_disabled": all(data[label]["config"].get("CONFIG_BPF_STREAM_PARSER") == "n" for label in LABELS),
        "historical_six_pairs_reproduced": all(row["reproduced"] for row in pairs),
        "original_drift_matches_expected_54_names": expected_drift,
        "all_baseline_target_crcs_restored": restored,
        "same_original_and_lean_export_sets": same_export_sets,
        "new_vpnhide_exports_unchanged": stable_new_exports,
    }
    if expected_new_exports is not None:
        gates["expected_new_vpnhide_exports_present"] = (
            len(added_original) == len(added_lean) == expected_new_exports)
    full_historical_pairs = []
    if expected is not None:
        expected_changes = expected.get("changed", {})
        if set(expected_changes) != EXPECTED_CHANGED:
            errors.append("--expected changed set is not the historical 54-symbol set")
        for symbol, values in sorted(expected_changes.items()):
            if not isinstance(values, (list, tuple)) or len(values) != 2:
                errors.append(f"--expected malformed pair: {symbol}")
                continue
            expected_b, expected_d = values
            actual_b, actual_d = baseline["exports"].get(symbol), original["exports"].get(symbol)
            full_historical_pairs.append({"symbol": symbol, "historical_baseline": expected_b,
                                          "historical_original": expected_d,
                                          "baseline": actual_b, "original": actual_d,
                                          "reproduced": actual_b == expected_b and actual_d == expected_d})
        gates["historical_54_pairs_reproduced"] = (
            len(full_historical_pairs) == 54 and all(row["reproduced"] for row in full_historical_pairs))
    gates["evidence_complete"] = not errors
    result = {
        "schema_version": 1,
        "status": "TARGET_CRC_RESTORED" if all(gates.values()) else "NOT_CONFIRMED",
        "scope": "Object-level exported genksyms CRCs of all supplied translation units",
        "gates": gates,
        "errors": errors,
        "mandatory_targets": list(TARGETS),
        "targets": sorted(set().union(*(data[label]["objects"].keys() for label in LABELS))),
        "object_files": {label: {target: obj["files"] for target, obj in data[label]["objects"].items()}
                         for label in LABELS},
        "export_counts": {label: len(data[label]["exports"]) for label in LABELS},
        "object_export_counts": {label: {target: len(obj["exports"]) for target, obj in data[label]["objects"].items()}
                                 for label in LABELS},
        "config_differences": config_differences,
        "historical_pairs": pairs,
        "full_historical_pairs": full_historical_pairs,
        "new_vpnhide_exports": {"expected_count": expected_new_exports,
                                "original_count": len(added_original), "lean_count": len(added_lean),
                                "comparison": new_export_comparison},
        "expected_original_changed_count": len(EXPECTED_CHANGED),
        "observed_original_changed_count": len(observed_changed),
        "missing_expected_original_changes": sorted(EXPECTED_CHANGED - observed_changed),
        "unexpected_original_changes": sorted(observed_changed - EXPECTED_CHANGED),
        "comparisons": comparisons,
        "evidence_sha256": hashes,
        "type_evidence_file": "type-differences.json",
        "linked_image_built": False,
        "private_module_imports_checked": False,
        "module_loading_tested": False,
        "device_modified": False,
        "proves_structural_abi": False,
        "proves_vpnhide_runtime_behavior": False,
    }
    return result, {
        "schema_version": 1,
        "interpretation": "genksyms type graph differences and shortest reference paths; not field-offset or runtime proof",
        "comparisons": type_differences,
    }


def markdown(report: dict) -> str:
    lines = ["# VPNHide object-level KMI experiment", "", f"Status: **{report['status']}**", "",
             "The experiment requires the same effective configuration for baseline, original VPNHide, and lean header.",
             "The gates below check this requirement and reproduce the historical CRC regression before assessing the candidate.", "",
             "| Gate | Result |", "|---|---|"]
    lines.extend(f"| {name} | {'PASS' if passed else 'FAIL'} |" for name, passed in report["gates"].items())
    lines.extend(["", "| Comparison | Changed common CRCs | Added exports | Removed exports |", "|---|---:|---:|---:|"])
    for name, comparison in report["comparisons"].items():
        lines.append(f"| {name} | {len(comparison['changed'])} | {len(comparison['added'])} | {len(comparison['removed'])} |")
    lines.extend(["", "## Six imports implicated by the earlier private module audit", "",
                  "| Export | Baseline | Original VPNHide | Lean header | Historical pair reproduced |", "|---|---|---|---|---|"])
    for row in report["historical_pairs"]:
        lines.append(f"| `{row['symbol']}` | `{row['baseline']}` | `{row['original']}` | `{row['lean']}` | {'yes' if row['reproduced'] else 'no'} |")
    if report["errors"]:
        lines.extend(["", "## Incomplete evidence", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    lines.extend(["", "## Scope", "",
                  "This report covers exported CRCs in all supplied object files, with six known affected objects required.",
                  "It does not build or assess a linked Image,",
                  "recheck the private module manifest, load modules, change a device, or prove structural ABI or VPNHide runtime behavior.",
                  "Full type-definition differences and shortest dependency paths are in `type-differences.json`.", ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--expected", type=Path, help="JSON containing the historical 54-symbol changed map")
    parser.add_argument("--expected-new-exports", type=int,
                        help="Required number of new VPNHide exports (23 in the complete object experiment)")
    args = parser.parse_args(argv)
    evidence = args.evidence.resolve()
    if not evidence.is_dir():
        parser.error(f"evidence directory does not exist: {evidence}")
    if args.expected_new_exports is not None and args.expected_new_exports < 0:
        parser.error("--expected-new-exports cannot be negative")
    expected = None
    if args.expected:
        try:
            expected = json.loads(args.expected.read_text())
        except (OSError, ValueError) as exc:
            parser.error(f"cannot read --expected: {exc}")
    report, type_differences = analyze(evidence, expected, args.expected_new_exports)
    (evidence / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (evidence / "report.md").write_text(markdown(report))
    (evidence / "type-differences.json").write_text(json.dumps(type_differences, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "gates": report["gates"],
                      "export_counts": report["export_counts"],
                      "original_changed": report["observed_original_changed_count"],
                      "lean_changed": len(report["comparisons"]["baseline_to_lean"]["changed"]),
                      "errors": report["errors"]}, indent=2))
    return 0 if report["status"] == "TARGET_CRC_RESTORED" else 1


if __name__ == "__main__":
    sys.exit(main())
