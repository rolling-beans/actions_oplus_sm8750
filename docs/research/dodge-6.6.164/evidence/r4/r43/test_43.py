"""Run with no arguments from Git, or pass the R4.3 pre-AVB file for byte-level negative controls."""
from pathlib import Path
import sys
import tempfile
import unittest

import check_43 as c


class Receipts(unittest.TestCase):
    def setUp(self):
        self.run = c.load(c.HERE / "candidate.json")
        self.stock = c.load(c.HERE / "stock.json")

    def rejects(self, msg):
        with self.assertRaisesRegex(ValueError, msg):
            c.check_records(self.run, self.stock)

    def test_receipt(self):
        c.check_git()

    def test_other_image(self):
        self.run["pre_avb"]["kernel_sha256"] = "0"*64
        self.rejects("lineage")

    def test_no_lkm(self):
        self.stock["init_boot_ko"] = ["kernelsu.ko"]
        self.rejects("stock proof")

    def test_wrong_init_boot(self):
        self.run["required_clean_init_boot_sha256"] = self.run["stock_boot_sha256"]
        self.rejects("lineage")

    def test_default_metadata(self):
        self.run["comparison"]["explicit"]["metadata"] = c.aosp.METADATA[:2]
        self.rejects("layout")

    def test_another_rollback_index_location(self):
        self.stock["binding"]["boot_chain_location"] += 1
        self.rejects("stock proof")

    def test_changed_flags(self):
        self.stock["binding"]["original_flags"] = 0
        self.rejects("stock proof")

    def test_stale_signature(self):
        self.run["avb"]["original_chain_valid_for_candidate"] = True
        self.rejects("old signature")

    def test_unknown_loader(self):
        self.run["avb"]["loader_decision"] = "allow"
        self.rejects("scope")

    def test_no_implicit_permission(self):
        for key in ("boot_tested", "boot_allowed", "release_allowed", "flashable"):
            with self.subTest(key=key):
                self.run[key] = True
                self.rejects("scope")
                self.run[key] = False

    def test_tool_swap(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"mkbootimg.py").write_text("raise RuntimeError('must never be run')")
            with self.assertRaisesRegex(ValueError, "tool identity"):
                c.aosp.prepare(folder, folder)

    def test_no_symlinks(self):
        with tempfile.TemporaryDirectory() as work:
            link = Path(work)/"candidate"
            link.symlink_to(c.INPUT)
            with self.assertRaisesRegex(ValueError, "regular input"):
                c.read(link)


class Payload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = c.read(cls.path)
        cls.header = c.original_header()
        n = c.load(c.INPUT)["image"]["bytes"]
        cls.image = cls.raw[c.PAGE:c.PAGE+n]
        c.check_payload(cls.raw, cls.header, cls.image)

    def reject_byte(self, offset, message):
        bad = bytearray(self.raw)
        bad[offset] ^= 1
        with self.assertRaisesRegex(ValueError, message):
            c.check_payload(bad, self.header, self.image)

    def test_positive(self):
        raw, info = c.construct(self.header, self.image)
        self.assertEqual(raw, self.raw)
        self.assertEqual(info, c.load(c.HERE/"candidate.json")["pre_avb"])

    def test_length(self):
        self.reject_byte(8, "kernel_size")

    def test_format(self):
        for pos in (0, 12, 16, 20, 24, 40, 44, 1580, 4095):
            with self.subTest(pos=pos):
                self.reject_byte(pos, "unexpected header fields")

    def test_image(self):
        self.reject_byte(c.PAGE, "kernel content")

    def test_padding(self):
        self.reject_byte(-1, "padding")

    def test_truncate(self):
        with self.assertRaisesRegex(ValueError, "pre-AVB end"):
            c.check_payload(self.raw[:-1], self.header, self.image)

    def test_trailer(self):
        with self.assertRaisesRegex(ValueError, "pre-AVB end"):
            c.check_payload(self.raw+b"\0", self.header, self.image)


if __name__ == "__main__":
    c.require(len(sys.argv) in (1, 2), "optional pre-AVB payload path")
    loader = unittest.defaultTestLoader
    tests = loader.loadTestsFromTestCase(Receipts)
    if len(sys.argv) == 2:
        Payload.path = Path(sys.argv[1])
        tests.addTests(loader.loadTestsFromTestCase(Payload))
    sys.exit(0 if unittest.TextTestRunner().run(tests).wasSuccessful() else 1)
