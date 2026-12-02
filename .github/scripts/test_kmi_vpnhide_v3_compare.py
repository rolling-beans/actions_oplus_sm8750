#!/usr/bin/env python3
"""Acceptance-boundary tests for the explicitly pinned current-main contract."""

from pathlib import Path
import tempfile
import unittest

import kmi_vpnhide_v3_compare as subject


CONFIG = "CONFIG_MODVERSIONS=y\nCONFIG_VPNHIDE=y\n# CONFIG_BPF_STREAM_PARSER is not set\n"


class CurrentComparatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for filename, value in (
            ("profile.txt", subject.PROFILE),
            ("vpnhide-backend-revision.txt", subject.BACKEND_SHA),
            ("kernel-source-revision.txt", subject.KERNEL_SHA),
        ):
            (self.root / filename).write_text(value + "\n")
        for label in subject.legacy.LABELS:
            (self.root / label).mkdir()
            (self.root / label / "effective.config").write_text(CONFIG)
            for i, target in enumerate(sorted(subject.KERNEL_OBJECTS), 1):
                exports = {} if target in subject.NON_EXPORTING else {
                    f"kernel_export_{i}": f"0x{i + (1000 if label == 'original' else 0):08x}"}
                self.write_object(label, target, exports,
                                  member_type="long" if label == "original" else "int")
            if label != "baseline":
                for target, names in subject.BACKEND_EXPORTS.items():
                    self.write_object(label, target,
                                      {name: f"0x{i:08x}" for i, name in enumerate(sorted(names), 100)})

    def cmd_path(self, label, target):
        stem = Path(target)
        return self.root / label / stem.parent / f".{stem.name}.o.cmd"

    def types_path(self, label, target):
        return self.root / label / f"{target}.symtypes"

    def write_object(self, label, target, exports, member_type="int"):
        cmd = self.cmd_path(label, target)
        cmd.parent.mkdir(parents=True, exist_ok=True)
        cmd.write_text("cmd = clang fixture.c\n" + "".join(
            f"#SYMVER {name} {crc}\n" for name, crc in exports.items()))
        self.types_path(label, target).write_text(
            "" if not exports else
            "".join(f"{name} int {name} ( s#node * )\n" for name in exports)
            + f"s#node struct node {{ {member_type} member ; }}\n")

    def report(self):
        return subject.analyze(self.root, subject.PROFILE)[0]

    def assert_failed(self, gate):
        report = self.report()
        self.assertEqual(report["status"], "NOT_CONFIRMED")
        self.assertFalse(report["gates"][gate])
        return report

    def test_complete_current_fixture_does_not_require_historical_crcs(self):
        report = self.report()
        self.assertEqual(report["status"], "TARGET_CRC_RESTORED")
        self.assertEqual(report["new_vpnhide_exports"]["original_count"], 37)
        self.assertEqual(report["historical_contract"]["applicability"], "NOT_APPLICABLE")
        self.assertNotIn("historical_six_pairs_reproduced", report["gates"])
        self.assertEqual(report["type_table_mismatches"]["baseline_to_lean"], [])

    def test_missing_kernel_symbol_is_not_hidden_by_equal_original_and_lean(self):
        for label in ("original", "lean"):
            self.write_object(label, "net/core/sock", {})
        self.assert_failed("all_baseline_target_crcs_restored")

    def test_residual_kernel_crc_fails(self):
        path = self.cmd_path("lean", "net/ipv4/route")
        text = path.read_text()
        crc = text.split("#SYMVER ", 1)[1].split()[1]
        path.write_text(text.replace(crc, "0xdeadbeef"))
        self.assert_failed("all_baseline_target_crcs_restored")

    def test_kernel_type_drift_fails_even_when_crcs_match(self):
        path = self.types_path("lean", "net/ipv4/fib_trie")
        path.write_text(path.read_text().replace("int member", "long member"))
        report = self.assert_failed("all_kernel_type_tables_restored")
        self.assertTrue(report["gates"]["all_baseline_target_crcs_restored"])

    def test_backend_type_drift_fails_even_when_crcs_match(self):
        path = self.types_path("lean", "security/vpnhide/hook_netlink")
        path.write_text(path.read_text().replace("int member", "long member"))
        report = self.assert_failed("all_backend_type_tables_preserved")
        self.assertTrue(report["gates"]["new_vpnhide_exports_unchanged"])

    def test_missing_new_export_in_both_variants_fails(self):
        for label in ("original", "lean"):
            self.write_object(label, "security/vpnhide/core", {})
        report = self.assert_failed("expected_new_vpnhide_exports_present")
        self.assertFalse(report["gates"]["exact_37_backend_exports_in_expected_objects"])

    def test_wrong_new_export_name_fails_even_with_37_exports(self):
        for label in ("original", "lean"):
            self.write_object(label, "security/vpnhide/core", {"vpnhide_wrong": "0x00000064"})
        report = self.assert_failed("exact_37_backend_exports_in_expected_objects")
        self.assertTrue(report["gates"]["expected_new_vpnhide_exports_present"])

    def test_new_export_crc_drift_fails(self):
        self.write_object("lean", "security/vpnhide/core", {
            "vpnhide_should_hide_ifname": "0xdeadbeef"})
        self.assert_failed("new_vpnhide_exports_unchanged")

    def test_omitted_new_translation_unit_in_all_variants_fails(self):
        for label in subject.legacy.LABELS:
            self.cmd_path(label, "net/core/neighbour").unlink()
            self.types_path(label, "net/core/neighbour").unlink()
        self.assert_failed("all_25_kernel_and_4_backend_objects_present")

    def test_different_configuration_fails(self):
        (self.root / "lean/effective.config").write_text(CONFIG + "CONFIG_EXAMPLE=y\n")
        self.assert_failed("same_effective_config")

    def test_wrong_source_revision_fails(self):
        (self.root / "vpnhide-backend-revision.txt").write_text("1d68113\n")
        self.assert_failed("pinned_profile_and_sources")

    def test_unknown_profile_rejected(self):
        with self.assertRaises(ValueError):
            subject.analyze(self.root, "legacy")


if __name__ == "__main__":
    unittest.main()
