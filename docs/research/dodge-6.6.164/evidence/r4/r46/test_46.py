"""Offline consistency checks of the reported USB and first stock boot observations."""
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


stock = read("stock.json")
before = read("../r44/state.json")
usb = read("../r45/usb.json")
q = usb["getvar"]
b = stock["boot_control"]
z = stock["zram"]


class StockBoot(unittest.TestCase):
    def test_preflight(self):
        self.assertEqual(len(q), 14)
        self.assertEqual((usb["device_count"], q["product"], q["is-userspace"], q["unlocked"]),
                         (1, "sun", "no", "yes"))
        self.assertEqual(q["snapshot-update-status"], "snapshotted")
        self.assertEqual(q["slot-unbootable:a"], "no")
        self.assertEqual(q["slot-successful:b"], "no")

    def test_windows_originals(self):
        original = read("../r41/originals.json")
        for part in ("boot", "init_boot"):
            host = usb["host_images"][part]
            self.assertEqual(host["bytes"], original[part]["bytes"])
            self.assertEqual(host["sha256"], original[part]["sha256"])
            self.assertEqual(int(q["partition-size:" + part + "_b"], 16), host["bytes"])

    def test_slots(self):
        self.assertTrue(b["matching_getters"])
        self.assertEqual(len(set(b["samples_utc"])), 2)
        self.assertEqual((b["current"], b["active_next"], b["number"], b["merge"]), (1, 1, 2, 0))
        self.assertEqual(b["current"], before["boot_control"]["active_next"])
        self.assertEqual(q["current-slot"], b["slots"][b["current"]]["suffix"][1:])
        self.assertEqual(b["slots"], [dict(suffix="_a", bootable=False, successful=True),
                                      dict(suffix="_b", bootable=True, successful=True)])

    def test_ota(self):
        ota = stock["virtual_ab"]
        self.assertCountEqual(ota["completed"], before["virtual_ab"]["snapshot_prefix_state_1"])
        self.assertEqual((len(ota["completed"]), ota["update_result"], ota["cleanup"]),
                         (7, "OTA_SUCCESSFUL", "ErrorCode::kSuccess"))
        self.assertEqual((ota["metadata_state_bytes"], ota["snapshots"], ota["resumes"]), (0, 0, 0))
        self.assertTrue(ota["snapshot_boot_enoent"])

    def test_stock_identity(self):
        self.assertEqual(stock["incremental"], 37)
        self.assertEqual(stock["kernel"], before["stored_b"]["stock_release"])
        current = stock["running"]
        self.assertEqual(current["boot_b_sha256"], usb["host_images"]["boot"]["sha256"])
        self.assertEqual(current["ikconfig_gz_sha256"], before["stored_b"]["stock_ikconfig_gz_sha256"])
        self.assertEqual((current["root_uid"], current["selinux"]), (0, "Enforcing"))

    def test_drivers(self):
        cms = read("../../r3/preboot/cms.json")
        r2 = (HERE.parents[2] / "R2-zram-investigation.ru.md").read_text()
        self.assertEqual(set(z["modules"]), {"zram", "zsmalloc"})
        for mod, item in z["modules"].items():
            self.assertIn(mod, stock["running"]["selected_live_modules"])
            self.assertEqual(item["sha256"], cms["files"][mod + ".ko"])
            self.assertIn(item["build_id"], r2)
            self.assertTrue(item["elf_note_matches"] and item["sig_marker"])
        self.assertLess(z["zsmalloc_loaded_s"], z["zram_load_start_s"])
        self.assertLess(z["zram_load_start_s"], z["zram_loaded_s"])

    def test_swap(self):
        self.assertEqual(z["capacity_sectors_512"] * 512, 6 << 30)
        self.assertEqual(z["swap_kib"], (6 << 20) - 4)
        self.assertTrue(z["swapoff_success"] and z["reset_success"])
        self.assertLess(z["capacity_up_s"], z["adding_swap_s"])
        self.assertLess(z["adding_swap_s"], z["capacity_zero_s"])

    def test_no_pre_reset_claim(self):
        self.assertEqual(z["ikconfig"]["ZRAM_WRITEBACK"], "y")
        self.assertTrue(z["writeback_interface_exists"])
        self.assertIsNone(z["actual_swap_algorithm"])
        self.assertIsNone(z["pre_reset_bd_stat"])
        self.assertIsNone(z["pre_reset_backing_dev"])
        first, last = z["post_reset_samples"]
        self.assertLess(z["capacity_zero_s"], first["uptime"])
        self.assertLess(first["uptime"], last["uptime"])
        for sample in (first, last):
            self.assertEqual((sample["backing_dev"], sample["bd_stat"]), ("none", [0, 0, 0]))
            self.assertEqual((sample["disksize"], sample["swap_total_kib"]), (0, 0))

    def test_scope(self):
        self.assertFalse(stock["flash_performed"] or stock["slot_set_manually"])
        self.assertEqual(stock["custom_354"], dict(review="REVIEW_REQUIRED", boot_allowed=False,
                                                   boot_tested=False, release_allowed=False))


if __name__ == "__main__":
    unittest.main()
