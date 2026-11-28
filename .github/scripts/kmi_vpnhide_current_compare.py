#!/usr/bin/env python3
"""Strict current-main KMI contract; the historical experiment stays unchanged."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import kmi_vpnhide_compare as legacy


PROFILE = "current-main-bc554480"
BACKEND_SHA = "bc55448046fd120c25ab110697deccec74681eaa"
KERNEL_SHA = "7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b"
KERNEL_OBJECTS = frozenset("""
kernel/bpf/syscall
net/core/dev_ioctl net/core/fib_rules net/core/net-procfs net/core/rtnetlink net/core/sock
net/ipv4/fib_semantics net/ipv4/fib_trie net/ipv4/devinet net/ipv4/route
net/ipv4/udp net/ipv4/ip_sockglue
net/ipv6/ip6_fib net/ipv6/route net/ipv6/addrconf
net/ipv6/udp net/ipv6/af_inet6 net/ipv6/datagram
net/sched/sch_api net/socket
""".split())
# Taken from EXPORT_SYMBOL_GPL declarations at BACKEND_SHA. At kernel 6.6,
# both BPF exports are present. No expected CRC is derived from a candidate run.
BACKEND_EXPORTS = {
    "security/vpnhide/core": frozenset(["vpnhide_should_hide_ifname"]),
    "security/vpnhide/hook_fs": frozenset([
        "vpnhide_bpf_lookup_elem", "vpnhide_bpf_lookup_batch"]),
    "security/vpnhide/hook_netlink": frozenset("""
        vpnhide_rewrite_getroute vpnhide_hidden_route_reply
        vpnhide_should_hide_dev_hook vpnhide_should_hide_ioctl_name
        vpnhide_should_hide_ioctl vpnhide_should_hide_ifconf
        vpnhide_should_hide_qdisc vpnhide_should_hide_dev vpnhide_skip_fib_rule
    """.split()),
    "security/vpnhide/hook_socket": frozenset("""
        vpnhide_setsockopt_sock vpnhide_deny_bind_index vpnhide_getsockopt_post
        vpnhide_pktinfo4_post vpnhide_pktinfo6_post vpnhide_connect_pre
        vpnhide_bind_pre vpnhide_bind_post vpnhide_listen_post
        vpnhide_getname_post vpnhide_inet6_bind_ll vpnhide_udpv6_sendmsg_ll
        vpnhide_udp_sendmsg vpnhide_udp_sendmsg_pre vpnhide_bind
        vpnhide_connect vpnhide_getname vpnhide_setsockopt vpnhide_getsockopt
    """.split()),
}
NEW_EXPORTS = frozenset().union(*BACKEND_EXPORTS.values())
assert len(KERNEL_OBJECTS) == 20 and len(NEW_EXPORTS) == 31


def analyze(evidence: Path, profile: str) -> tuple[dict, dict]:
    if profile != PROFILE:
        raise ValueError(f"unsupported profile: {profile}")
    # Reuse the strict parsers and full graph reporting, not the historical
    # expected-drift contract. That contract remains available in legacy mode.
    report, types = legacy.analyze(evidence, expected_new_exports=31)
    data, _, _ = legacy.collect(evidence)
    gates = report["gates"]
    historical = {
        key: gates.pop(key) for key in
        ("historical_six_pairs_reproduced", "original_drift_matches_expected_54_names")
    }
    expected_objects = {
        label: KERNEL_OBJECTS | (set(BACKEND_EXPORTS) if label != "baseline" else set())
        for label in legacy.LABELS
    }
    object_differences = {}
    for label in legacy.LABELS:
        observed = set(data[label]["objects"])
        object_differences[label] = {
            "missing": sorted(expected_objects[label] - observed),
            "unexpected": sorted(observed - expected_objects[label]),
        }
    gates["all_20_kernel_and_4_backend_objects_present"] = all(
        not entry["missing"] and not entry["unexpected"]
        for entry in object_differences.values())
    # The old set had one export-free TU (net-procfs); both newly covered TUs
    # export symbols. Prevent an empty object record from satisfying coverage.
    gates["all_19_exporting_kernel_objects_have_exports"] = all(
        data[label]["objects"].get(target, {}).get("exports")
        for label in legacy.LABELS
        for target in KERNEL_OBJECTS - {"net/core/net-procfs"})
    backend_sets = {}
    for label in ("original", "lean"):
        backend_sets[label] = {
            target: sorted(data[label]["objects"].get(target, {}).get("exports", {}))
            for target in BACKEND_EXPORTS
        }
    gates["exact_31_backend_exports_in_expected_objects"] = all(
        set(backend_sets[label][target]) == wanted
        for label in ("original", "lean") for target, wanted in BACKEND_EXPORTS.items())
    gates["only_expected_31_exports_added_to_baseline"] = all(
        set(report["comparisons"][f"baseline_to_{label}"]["added"]) == NEW_EXPORTS
        for label in ("original", "lean"))
    # Compare complete parsed type tables, not only changed export CRCs.
    type_mismatches = {}
    for old, new, targets in (
        ("baseline", "lean", KERNEL_OBJECTS),
        ("original", "lean", set(BACKEND_EXPORTS)),
    ):
        key = f"{old}_to_{new}"
        type_mismatches[key] = []
        for target in sorted(targets):
            before = data[old]["objects"].get(target)
            after = data[new]["objects"].get(target)
            if before is None or after is None or before["types"] != after["types"]:
                type_mismatches[key].append(target)
    gates["all_kernel_type_tables_restored"] = not type_mismatches["baseline_to_lean"]
    gates["all_backend_type_tables_preserved"] = not type_mismatches["original_to_lean"]
    provenance = {}
    for filename, wanted in (
        ("vpnhide-backend-revision.txt", BACKEND_SHA),
        ("kernel-source-revision.txt", KERNEL_SHA),
        ("profile.txt", PROFILE),
    ):
        try:
            observed = (evidence / filename).read_text().strip()
        except (OSError, UnicodeError) as exc:
            observed = None
            report["errors"].append(f"{filename}: {exc}")
        provenance[filename] = {"expected": wanted, "observed": observed}
    gates["pinned_profile_and_sources"] = all(
        entry["expected"] == entry["observed"] for entry in provenance.values())
    gates["evidence_complete"] = not report["errors"]
    report.update({
        "schema_version": 2,
        "profile": PROFILE,
        "status": "TARGET_CRC_RESTORED" if all(gates.values()) else "NOT_CONFIRMED",
        "scope": "All 20 current-injector kernel TUs and four backend TUs",
        "mandatory_targets": sorted(KERNEL_OBJECTS | set(BACKEND_EXPORTS)),
        "object_coverage": object_differences,
        "backend_export_names_by_object": backend_sets,
        "type_table_mismatches": type_mismatches,
        "pinned_provenance": provenance,
        "historical_contract": {
            "applicability": "NOT_APPLICABLE",
            "reason": "The pinned current injector adds two kernel TUs and eight backend exports, and may add net/nexthop.h; the previous 54-symbol global drift contract belongs to backend 1d68113.",
            "legacy_diagnostics_only": historical,
        },
    })
    # Explicitly label the inherited names/pairs as historical diagnostics.
    report["historical_expected_original_changed_count"] = report.pop("expected_original_changed_count")
    report["historical_missing_original_changes"] = report.pop("missing_expected_original_changes")
    report["historical_unexpected_original_changes"] = report.pop("unexpected_original_changes")
    types["profile"] = PROFILE
    return report, types


def markdown(report: dict) -> str:
    lines = ["# VPNHide current-main KMI experiment", "",
             f"Profile: `{report['profile']}`", "", f"Status: **{report['status']}**", "",
             "The current contract requires all 20 kernel TUs and four backend TUs, identical effective configuration, restoration of all baseline exports and type tables, and preservation of all 31 current backend exports and backend type tables.", "",
             "The historical 54-symbol global-drift contract is **not applicable** to this newer injector. Historical observations are retained only as diagnostics; no candidate CRCs are used as acceptance expectations.", "",
             "| Gate | Result |", "|---|---|"]
    lines.extend(f"| {name} | {'PASS' if passed else 'FAIL'} |" for name, passed in report["gates"].items())
    lines.extend(["", "| Comparison | Changed common CRCs | Added exports | Removed exports |", "|---|---:|---:|---:|"])
    for name, comparison in report["comparisons"].items():
        lines.append(f"| {name} | {len(comparison['changed'])} | {len(comparison['added'])} | {len(comparison['removed'])} |")
    for label, targets in report["type_table_mismatches"].items():
        lines.extend(["", f"Type-table mismatches ({label}): " + (", ".join(targets) or "none")])
    if report["errors"]:
        lines.extend(["", "## Incomplete evidence", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    lines.extend(["", "## Scope", "",
                  "This object-level experiment does not establish boot success, runtime module loading, complete firmware coverage, structural ABI compatibility, or VPNHide behavior. A separate linked report records the full build when every object gate passes.", ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--profile", required=True, choices=[PROFILE])
    args = parser.parse_args()
    if not args.evidence.is_dir():
        parser.error(f"evidence directory does not exist: {args.evidence}")
    report, types = analyze(args.evidence, args.profile)
    (args.evidence / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.evidence / "type-differences.json").write_text(json.dumps(types, indent=2) + "\n")
    (args.evidence / "report.md").write_text(markdown(report))
    print(json.dumps({key: report[key] for key in
                      ("status", "profile", "gates", "export_counts", "errors", "type_table_mismatches")}, indent=2))
    return 0 if report["status"] == "TARGET_CRC_RESTORED" else 1


if __name__ == "__main__":
    sys.exit(main())
