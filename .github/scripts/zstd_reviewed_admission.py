#!/usr/bin/env python3
"""A narrowly scoped, evidence-bound exception for one measured ZSTD delta.

The generic comparison remains strict. This does not rewrite CRCs, hide type
changes, relax MODVERSIONS, assert live firmware hasn't changed, or authorize
boot/flashing. Any new source/tool/layout/export delta requires a new review.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / "zstd-reviewed-delta.json"
AUDIT = HERE.parents[1] / "kmi/zstd-r2-20261203/live-consumers/module-audit-public.json"
AUDIT_SHA256 = "7441b9ccef1976774df292db02e4b0ead6112ca7232c3513d168ce5468ac134c"
REVIEW_RUN = 47107506419
STEMS = ("zstd_common_module", "zstd_compress_module", "zstd_decompress_module")
COHORTS = {
    "normal_unique": (593, 29900, 4460),
    "vendor_boot_all": (399, 17022, 2120),
    "vendor_boot_normal_load_closure": (125, 4833, 606),
    "currently_loaded": (570, 27825, 3987),
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def canonical(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()


def read_review():
    c = json.loads(CONTRACT.read_text())
    if (c["schema"], c["profile"], c["review_run"], c["export_count"]) != (1, "zstd-160", REVIEW_RUN, 17453):
        raise ValueError("unexpected review identity")
    if c["zstd_commit"] != "916e8e70b33317d469a41ee837e47317807815c8":
        raise ValueError("unexpected ZSTD revision")
    if len(c["changed_exports"]) != 13 or set(c["layout_delta_names"]) != {"ZSTD_CCtx_s", "ZSTD_DDict_s"}:
        raise ValueError("unexpected reviewed scope")
    for old, new in c["changed_exports"].values():
        if old[1:] != new[1:] or old[0] == new[0]:
            raise ValueError("review may not change provider/class/namespace")
    if c["audit_sha256"] != AUDIT_SHA256 or digest(AUDIT) != AUDIT_SHA256:
        raise ValueError("consumer audit is missing or not the exact reviewed report")
    return c, json.loads(AUDIT.read_text())


def consumer_checks(c, report):
    expected_counts = {"vendor_dlkm": 498, "system_dlkm": 95, "vendor_boot": 399,
                       "init_boot": 0, "odm": 0, "odm_dlkm": 0}
    checks = {
        "review_consumer_run": report["reference_run"] == c["review_run"],
        "review_consumer_linked_reference": (
            report["baseline_symvers_sha256"] == c["control"]["linked_raw_reference_sha256"]
            and report["candidate_symvers_sha256"] == c["candidate"]["linked_raw_reference_sha256"]),
        "review_consumer_coverage": (
            report["source_counts"] == expected_counts and report["unique_binary_modules"] == 593
            and report["boot_ramdisk_duplicate_matches"] == 399
            and report["currently_loaded_modules"] == 570 and report["loaded_not_in_capture"] == 0
            and report["vendor_boot_normal_load_list"] == 123 and report["vendor_boot_recovery_load_list"] == 399
            and report["vendor_boot_normal_load_dependency_closure"] == 125
            and report["vendor_boot_normal_load_unresolved_dependency_count"] == 0
            and report["same_boot_id_and_active_slot_through_capture"] is True
            and report["exact_filesystem_inventory_matches_archive"] is True
            and report["nonregular_module_members"] == 0),
        "review_consumer_independent_parse": (
            report["independent_kmod_import_export_checks"] == 593
            and report["undefined_symbol_table_checked"] == 593
            and report["incomplete_module_count"] == 0
            and report["actual_import_count"] == 34360
            and report["undefined_symbol_entries"] == 33767
            and report["unversioned_undefined_symbol_entries"] == 0),
    }
    groups = report["all_import_comparison"]
    checks["review_consumer_all_imports_match"] = set(groups) == set(COHORTS) and all(
        set(groups[group]) == {"baseline", "candidate"} and all(
            row["modules"] == n and row["nonmatching"] == 0
            and row["counts"] == {"matched_vmlinux": kern, "matched_module": mod}
            for row in groups[group].values()) for group, (n, kern, mod) in COHORTS.items()
    )
    changed = report["changed_symbol_consumers"]
    all_wrappers = report["all_48_zstd_wrapper_consumers"]
    zero = {"versioned_imports": 0, "undefined_references": 0,
            "loaded_importers": 0, "early_importers": 0}
    checks["review_consumer_no_direct_zstd_refs"] = (
        set(changed) == set(c["changed_exports"]) and len(all_wrappers) == 48
        and set(changed) <= set(all_wrappers)
        and all(row == zero for row in changed.values())
        and all(row == zero for row in all_wrappers.values())
        and report["all_zstd_fse_huf_symbol_references"] == {}
    )
    return checks


def linked_checks(c, old, new, comparison):
    return {
        "review_linked_exact_crc_pairs": comparison["changed_exports"] == c["changed_exports"],
        "review_linked_exact_count": len(old) == len(new) == c["export_count"],
        "review_linked_exact_tables": (
            canonical(old) == c["control"]["linked_table_sha256"]
            and canonical(new) == c["candidate"]["linked_table_sha256"]),
        "review_linked_config_unchanged": not comparison["config_delta"] and not comparison["required_config_failures"],
    }


def type_records(path):
    rows = {}
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        key, value = line.split(" ", 1)
        if key in rows or not value.strip():
            raise ValueError("duplicate or empty genksyms type record")
        rows[key] = value.rstrip()
    if not rows:
        raise ValueError("empty genksyms table")
    return rows


def paired_checks(c, report, a, b, old, new, comparison, la, lb, layouts, obj_a, obj_b):
    checks = consumer_checks(c, report)
    checks.update(linked_checks(c, old, new, comparison))
    checks["review_btf_exact_delta_names"] = set(layouts) == set(c["layout_delta_names"])
    for kind, path, layout, obj, table in (
        ("control", a, la, obj_a, old), ("candidate", b, lb, obj_b, new)
    ):
        expected = c[kind]
        checks[f"review_{kind}_exact_selected_btf"] = (
            canonical(layout["layouts"]) == expected["selected_layouts_sha256"]
            and len(layout["layouts"]) == expected["selected_layout_count"]
            and layout["missing_required"] == expected["missing_required"] == []
            and layout["missing_optional"] == expected["missing_optional"]
            and layout["multiple_definitions"] == expected["multiple_definitions"]
            and all(name in layout["layouts"] and canonical(layout["layouts"][name]) == value
                    for name, value in expected["reviewed_layout_sha256"].items()))
        checks[f"review_{kind}_exact_objects"] = (
            obj["status"] == "PASS" and obj["linked_mismatches"] == {}
            and obj["object_export_counts"] == expected["object_export_counts"]
            and len(obj["object_crc"]) == 48
            and canonical(obj["object_crc"]) == expected["object_crc_sha256"]
            and all(name in table and table[name][0] == crc for name, crc in obj["object_crc"].items()))
        checks[f"review_{kind}_exact_genksyms"] = all(
            canonical(type_records(path / "zstd-kmi" / f"{stem}.symtypes")) == expected["symtypes_sha256"][stem]
            for stem in STEMS
        )
        checks[f"review_{kind}_exact_sources_config_tools"] = all(
            digest(path / name) == value for name, value in expected["evidence_files_sha256"].items()
        )
    return checks
