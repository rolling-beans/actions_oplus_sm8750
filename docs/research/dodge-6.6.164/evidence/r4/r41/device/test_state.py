"""Replay consistency checks for the redacted R4.1 observations without a phone."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

import cow

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2]
DOC = EVIDENCE.parent
R3 = EVIDENCE / "r3"
PAGE = 4096


def read(path):
    return json.loads(path.read_bytes())


def fixture(count, size=None):
    """Create reversed logical order, including a zero terminator after full areas."""
    data = bytearray((2 + count + count // 256) * PAGE)
    struct.pack_into("<4I", data, 0, 0x70416E53, 1, 1, 8)
    original = bytearray((size if size is not None else count) * PAGE)
    for i in range(count):
        area, offset = divmod(i, 256)
        index = 1 + area * 257
        old, new = count - i - 1, index + offset + 1
        struct.pack_into("<QQ", data, index * PAGE + 16 * offset, old, new)
        block = struct.pack("<I", old + 1) * (PAGE // 4)
        data[new * PAGE:(new + 1) * PAGE] = block
        original[old * PAGE:(old + 1) * PAGE] = block
    return data, bytes(original)


class SnapshotTests(unittest.TestCase):
    def test_reverse_mapping_and_metadata_stride(self):
        for count in (1, 255, 256, 257, 513):
            with self.subTest(count=count):
                buf, reference = fixture(count)
                match = cow.compare(buf, reference)
                self.assertEqual(match["sha256"], hashlib.sha256(reference).hexdigest())
                self.assertEqual((match["exceptions"], match["from_base"]), (count, 0))

    def test_no_implicit_copy_from_reference(self):
        buf, reference = fixture(1, size=2)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            cow.compare(buf, reference)
        with self.assertRaisesRegex(ValueError, "base length"):
            cow.compare(buf, reference, bytes(PAGE))
        with self.assertRaisesRegex(ValueError, "different"):
            cow.compare(buf, reference, b"x" * len(reference))
        self.assertEqual(cow.compare(buf, reference, bytes(len(reference)))["from_base"], 1)

    def test_header_and_lengths(self):
        buf, reference = fixture(2)
        for offset in (0, 4, 8, 12):
            with self.subTest(offset=offset):
                bad = buf.copy()
                bad[offset] ^= 1
                with self.assertRaises(ValueError):
                    cow.compare(bad, reference)
        for data, expected in ((buf[:15], reference), (buf[:-1], reference),
                               (buf, reference[:-1]), (buf, b"")):
            with self.assertRaises(ValueError):
                cow.compare(data, expected)

    def test_out_of_bounds_duplicate_and_metadata_chunks(self):
        buf, reference = fixture(257)
        for old, new in ((257, 3), (256, 3), (255, 2), (255, 1), (255, 258), (255, 260)):
            with self.subTest(old=old, new=new):
                bad = buf.copy()
                struct.pack_into("<QQ", bad, PAGE + 16, old, new)
                with self.assertRaisesRegex(ValueError, "chunk"):
                    cow.compare(bad, reference)

    def test_corrupt_content_or_no_terminator(self):
        buf, reference = fixture(256)
        with self.assertRaisesRegex(ValueError, "terminator"):
            cow.compare(buf[:-PAGE], reference)
        buf[2 * PAGE + 42] ^= 1
        with self.assertRaisesRegex(ValueError, "different"):
            cow.compare(buf, reference)


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = read(HERE / "state.json")
        cls.ota = read(R3 / "preboot/ota.json")["partitions"]
        cls.vab = cls.state["virtual_ab"]
        cls.originals = read(HERE.parent / "originals.json")

    def test_source_slot_can_report_none(self):
        bc = self.state["boot_control"]
        self.assertTrue(bc["getters_equal"])
        self.assertEqual((bc["number"], bc["current"], bc["active_next"]), (2, 0, 1))
        self.assertEqual(bc["slots"], [dict(suffix="_a", bootable=True, successful=True),
                                       dict(suffix="_b", bootable=True, successful=False)])
        version, magic, saved, source = struct.unpack(
            "<BIBB", bytes.fromhex(self.vab["misc_prefix_at_32768"]))
        self.assertEqual((version, magic, saved, source), (2, 0x56740AB0, 2, 0))
        self.assertEqual(self.vab["snapshot_boot"], bc["slots"][source]["suffix"])
        reported = 0 if saved == 2 and bc["current"] == source else saved
        self.assertEqual((reported, bc["merge"], self.vab["hal_merge_between_reads"]), (0, 0, 0))
        self.assertEqual(self.vab["update_state"], 2)
        self.assertIsNone(self.vab["current_update_engine_status"])

    def test_ota_log_and_full_physical_hashes(self):
        recorded = self.vab["installation_sha256"]
        self.assertEqual(set(recorded), set(self.ota) | {"recovery"})
        for name, row in self.ota.items():
            self.assertEqual(recorded[name], row["sha256"], name)
        physical = self.state["stored_b"]["physical"]
        for name in ("boot", "dtbo", "vendor_boot", "recovery"):
            self.assertEqual(physical[name]["sha256"], recorded[name], name)
            if name in self.ota:
                self.assertEqual(physical[name]["bytes"], self.ota[name]["bytes"])
        # Physical padding was checked with the actual originals, absent here.
        for name in ("vbmeta", "vbmeta_system", "vbmeta_vendor"):
            self.assertEqual(physical[name]["bytes"], 65536)
            self.assertLess(self.originals[name]["bytes"], physical[name]["bytes"])
            self.assertNotEqual(physical[name]["sha256"], recorded[name])
        self.assertFalse(physical["init_boot"]["matches_original"])
        self.assertNotIn("sha256", physical["init_boot"])

    def test_complete_dlkm_from_cow_alone(self):
        snapshots, dlkm = self.vab["snapshots"], self.vab["dlkm_comparison"]
        self.assertEqual(set(snapshots), {name + "_b" for name in
                         ("odm", "product", "system", "system_ext", "vendor",
                          "system_dlkm", "vendor_dlkm")})
        self.assertEqual(set(dlkm), {"system_dlkm", "vendor_dlkm"})
        for slot_name, sn in snapshots.items():
            name = slot_name.removesuffix("_b")
            self.assertEqual((sn["state"], sn["snapshot_bytes"]), (1, sn["bytes"]))
            self.assertEqual(sn["bytes"], self.ota[name]["bytes"])
            if name in dlkm:
                match = dlkm[name]
                self.assertFalse(sn["using_snapuserd"])
                self.assertEqual((sn["cow_partition_bytes"], sn["cow_file_bytes"]),
                                 (0, match["cow_bytes"]))
                self.assertEqual((match["from_base"], match["chunk_bytes"]), (0, PAGE))
                self.assertEqual(match["exceptions"] * PAGE, sn["bytes"])
                self.assertEqual(match["bytes"], sn["bytes"])
                self.assertEqual(match["sha256"], self.originals[name]["sha256"])
                self.assertEqual(match["sha256"], self.ota[name]["sha256"])

    def test_distinct_running_and_stored_kernel(self):
        audit = (DOC / "Dodge-6.6.164-audit.ru.md").read_text()
        current = self.state["running_a"]
        stored = self.state["stored_a"]["boot"]
        self.assertIn(current["gnu_build_id"], audit)
        self.assertIn(current["btf_sha256"], audit)
        self.assertIn(stored["kernel_sha256"], audit)
        self.assertEqual((stored["kernel_offset"], stored["kernel_bytes"]), (4096, 44628480))
        config = (EVIDENCE / "ci/343/kernel.config").read_bytes()
        self.assertEqual(hashlib.sha256(config).hexdigest(), current["ikconfig_sha256"])
        lines = config.decode().splitlines()
        for line in ("CONFIG_HZ=300", "CONFIG_SWAP=y", "CONFIG_ZRAM=y", "CONFIG_ZSMALLOC=y",
                     "# CONFIG_ZRAM_WRITEBACK is not set", 'CONFIG_ZRAM_DEF_COMP="lz4kd"'):
            self.assertEqual(lines.count(line), 1)
        self.assertEqual(current["zram0"]["proc_swaps_entries"], [0, 0])
        self.assertEqual(current["zram0"]["swap_total_kib"], [0, 0])

    def test_distinguish_temporary_lkm_from_builtin(self):
        init = self.state["stored_b"]["init_boot"]
        original = self.originals["init_boot"]
        self.assertEqual(original["modules"], [])
        self.assertEqual(init["unique_paths"], original["unique_paths"] + len(init["added"]))
        self.assertEqual(init["changed"], ["init"])
        self.assertTrue(init["init_real_matches_original"])
        module, = init["modules"]
        self.assertEqual(module["file"], "kernelsu.ko")
        self.assertEqual(module["versions_section_bytes"], 0)
        self.assertEqual(module["undefined_global"],
                         module["in_stock_vmlinux"] + module["absent_from_stock_vmlinux"])
        self.assertIsNone(module["runtime_verified"])
        deps = read(R3 / "r35/dependency-versions-final.json")["dynamic"]
        diff = module["git_comparison"]
        self.assertEqual(diff["behind"], 0)
        self.assertIn(diff["revision"][:8], module["tag"])
        self.assertEqual(diff["base"], deps["bakasu"]["commit"])
        self.assertEqual(module["version_code_inferred"],
                         deps["bakasu"]["actual_driver_version_code"] + diff["ahead"])
        self.assertEqual(self.state["autoload"]["nomount_reported_a"],
                         deps["nomount"]["source_driver_version"])

    def test_no_runtime_or_release_inferred(self):
        ci = read(R3 / "r35/ci.json")
        candidate = self.state["candidate"]
        self.assertEqual(candidate["diagnostic"], ci["run"]["number"])
        self.assertEqual(self.state["review"], "REVIEW_REQUIRED")
        self.assertFalse(self.state["release_allowed"])
        self.assertFalse(self.state["boot_tested"])
        self.assertFalse(candidate["packaged"])
        self.assertFalse(candidate["boot_allowed"])
        self.assertFalse(self.state["recovery"]["offline_pair_on_usb_host_verified"])
        self.assertIsNone(self.state["boot_properties"]["loader_lock_verified_independently"])
        zram = read(R3 / "r35/zram.json")
        for key in ("runtime_zram_provider", "runtime_writeback", "runtime_swap"):
            self.assertIsNone(candidate[key])
            self.assertIsNone(zram[key.replace("zram_", "")])


if __name__ == "__main__":
    unittest.main()
