#!/usr/bin/env python3
"""Checks that incomplete or misleading KMI evidence cannot report success."""

from pathlib import Path
import tempfile
import unittest

import kmi_vpnhide_compare as subject


CONFIG = "CONFIG_MODVERSIONS=y\nCONFIG_VPNHIDE=y\n# CONFIG_BPF_STREAM_PARSER is not set\n"


class ComparatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        pairs = {}
        for index, symbol in enumerate(sorted(subject.EXPECTED_CHANGED), 1):
            pairs[symbol] = list(subject.HISTORICAL_PAIRS.get(
                symbol, (f"0x{index:08x}", f"0x{index + 65536:08x}")))
        self.expected = {"changed": pairs}
        for label in subject.LABELS:
            label_dir = self.root / label
            label_dir.mkdir()
            (label_dir / "effective.config").write_text(CONFIG)
            by_target = {target: {} for target in subject.TARGETS}
            for index, (symbol, values) in enumerate(pairs.items()):
                target = subject.TARGETS[index % len(subject.TARGETS)]
                by_target[target][symbol] = values[label == "original"]
            by_target["net/extra_no_exports"] = {}
            if label != "baseline":
                by_target["security/vpnhide/core"] = {"vpnhide_example": "0x12345678"}
            for target, exports in by_target.items():
                cmd = self.cmd_path(label, target)
                cmd.parent.mkdir(parents=True, exist_ok=True)
                cmd.write_text("cmd = clang example.c\n" + "".join(
                    f"#SYMVER {name} {crc}\n" for name, crc in exports.items()))
                if exports:
                    member_type = "long" if label == "original" else "int"
                    self.types_path(label, target).write_text(
                        "".join(f"{name} int {name} ( s#node * )\n" for name in exports)
                        + f"s#node struct node {{ {member_type} member ; s#node * next ; }}\n")
                else:
                    # Kbuild can emit an empty .symtypes for an export-free TU.
                    self.types_path(label, target).write_text("")

    def cmd_path(self, label, target):
        stem = Path(target)
        return self.root / label / stem.parent / f".{stem.name}.o.cmd"

    def types_path(self, label, target):
        return self.root / label / f"{target}.symtypes"

    def test_complete_fixture_and_export_free_objects(self):
        report, types = subject.analyze(self.root, self.expected)
        self.assertEqual(report["status"], "TARGET_CRC_RESTORED")
        self.assertEqual(report["observed_original_changed_count"], 54)
        self.assertEqual(report["new_vpnhide_exports"]["original_count"], 1)
        self.assertEqual(report["new_vpnhide_exports"]["lean_count"], 1)
        self.assertEqual(report["object_export_counts"]["baseline"]["net/extra_no_exports"], 0)
        entry = types["comparisons"]["baseline_to_original"][subject.TARGETS[0]]
        self.assertIn("s#node", entry["common_definition_changes"])
        paths = next(iter(entry["export_dependency_paths"].values()))
        self.assertIn("s#node", paths["changed_definition_paths"])

    def test_new_api_regression_is_not_hidden_by_restored_stock_crcs(self):
        cmd = self.cmd_path("lean", "security/vpnhide/core")
        cmd.write_text(cmd.read_text().replace("0x12345678", "0x12345679"))
        report, _ = subject.analyze(self.root, self.expected)
        self.assertEqual(report["status"], "NOT_CONFIRMED")
        self.assertTrue(report["gates"]["all_baseline_target_crcs_restored"])
        self.assertFalse(report["gates"]["new_vpnhide_exports_unchanged"])

    def test_missing_new_exports_in_both_variants_is_not_a_pass(self):
        for label in ("original", "lean"):
            self.cmd_path(label, "security/vpnhide/core").unlink()
            self.types_path(label, "security/vpnhide/core").unlink()
        report, _ = subject.analyze(self.root, self.expected, expected_new_exports=1)
        self.assertTrue(report["gates"]["new_vpnhide_exports_unchanged"])
        self.assertFalse(report["gates"]["expected_new_vpnhide_exports_present"])
        self.assertEqual(report["status"], "NOT_CONFIRMED")

    def test_missing_type_root_prevents_success(self):
        path = self.types_path("lean", subject.TARGETS[0])
        lines = path.read_text().splitlines()
        path.write_text("\n".join(lines[1:]) + "\n")
        report, _ = subject.analyze(self.root, self.expected)
        self.assertFalse(report["gates"]["evidence_complete"])
        self.assertEqual(report["status"], "NOT_CONFIRMED")

    def test_wrong_historical_pair_outside_six_is_detected(self):
        symbol = next(name for name in self.expected["changed"] if name not in subject.HISTORICAL_PAIRS)
        self.expected["changed"][symbol][0] = "0xdeadbeef"
        report, _ = subject.analyze(self.root, self.expected)
        self.assertTrue(report["gates"]["historical_six_pairs_reproduced"])
        self.assertFalse(report["gates"]["historical_54_pairs_reproduced"])
        self.assertEqual(report["status"], "NOT_CONFIRMED")

    def test_config_drift_prevents_success(self):
        (self.root / "lean" / "effective.config").write_text(CONFIG + "CONFIG_EXAMPLE=y\n")
        report, _ = subject.analyze(self.root, self.expected)
        self.assertFalse(report["gates"]["same_effective_config"])
        self.assertEqual(report["status"], "NOT_CONFIRMED")

    def test_strict_crc_records_and_conflicting_definitions(self):
        self.assertEqual(subject.parse_symvers("#SYMVER example 0xAB\n"), {"example": "0x000000ab"})
        for text in ("#SYMVER example nope", "#SYMVER example 0x100000000",
                     "#SYMVER example 0xab\n#SYMVER example 0xac"):
            with self.assertRaises(ValueError):
                subject.parse_symvers(text)
        with self.assertRaises(ValueError):
            subject.parse_symtypes("s#x struct x ;\ns#x struct x { int a ; }")

    def test_cycle_safe_shortest_paths_and_enum_constants(self):
        table = subject.parse_symtypes(
            "export int export ( s#node * , t#word )\n"
            "s#node struct node { s#node * next ; t#word value ; }\n"
            "t#word typedef int word [ E#SIZE ]\n"
            "E#SIZE 2\n"
            "override s#unused struct unused ;\n")
        paths = subject.dependency_paths(table, "export")
        self.assertEqual(paths["s#node"], ["export", "s#node"])
        self.assertEqual(paths["E#SIZE"], ["export", "t#word", "E#SIZE"])
        self.assertNotIn("s#unused", paths)


if __name__ == "__main__":
    unittest.main()
