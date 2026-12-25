"""Offline negative controls for the post-CI decision and archive handling."""
import io
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo

import check_353 as c


class Receipt(unittest.TestCase):
    def setUp(self):
        self.ci = c.load(c.HERE / "ci.json")
        self.zram = c.load(c.HERE / "zram353.json")

    def rejects(self, msg):
        with self.assertRaisesRegex(ValueError, msg):
            c.review(self.ci, self.zram)

    def test_receipt(self):
        c.review(self.ci, self.zram)

    def test_other_attempt(self):
        self.ci["run"]["attempt"] += 1
        self.rejects("run identity")

    def test_false_success(self):
        step, = [s for s in self.ci["job"]["steps"] if s["number"] == 50]
        step["conclusion"] = "success"
        self.rejects("step outcomes")

    def test_different_config(self):
        self.ci["artifacts"]["diag"]["entries"]["kout/.config"]["size"] += 1
        self.rejects("diagnostics")

    def test_cannot_infer_runtime(self):
        self.zram["runtime_writeback"] = False
        self.rejects("runtime")

    def test_permission(self):
        self.ci["boot_allowed"] = True
        self.rejects("scope")

    def test_extra_btf_change(self):
        self.zram["btf"]["extra"] = True
        self.rejects("zRAM or runtime")

    def test_archive_extra(self):
        self.ci["artifacts"]["review"] = {}
        self.rejects("archives")

    def test_no_image(self):
        self.ci["raw_image_preserved"] = True
        self.rejects("scope")

    def test_missing_status(self):
        self.ci["log_extract"]["test_counts"].pop()
        self.rejects("CI tests")


class Archive(unittest.TestCase):
    def extract(self, path, mode=0o100644, good=True):
        buf = io.BytesIO()
        with ZipFile(buf, "w") as archive:
            info = ZipInfo(path)
            info.external_attr = mode << 16
            archive.writestr(info, b"one")
        raw = buf.getvalue()
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            src = folder / "test.zip"
            src.write_bytes(raw)
            meta = dict(bytes=len(raw), sha256=c.digest(raw) if good else "0" * 64)
            return c.unpack(src, meta, folder / "data")

    def test_single_file(self):
        self.assertEqual(self.extract(c.PREFIX + "one"), {"one": c.entry(b"one")})

    def test_stale_digest(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.extract(c.PREFIX + "one", good=False)

    def test_no_links(self):
        with self.assertRaisesRegex(ValueError, "regular ZIP"):
            self.extract(c.PREFIX + "one", mode=0o120777)

    def test_reject_ambiguous_path(self):
        with self.assertRaisesRegex(ValueError, "unsafe"):
            self.extract(c.PREFIX + "sub/../one")


if __name__ == "__main__":
    unittest.main()
