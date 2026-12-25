"""Offline package gate. Works with no ROM files, private inputs or device access."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fetch410
import package410 as t
from package410 import ak, b, sha, E, HERE


class TestCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock = json.loads(t.LOCK.read_text())
        cls.digests = cls.lock["members_sha256"]
        cls.reference = json.loads((E / "r48/package.json").read_text())
        cls.core = (HERE / "core410.sh").read_text()

    def test_scope_and_names(self):
        self.assertEqual(self.lock["name"], t.NAME)
        self.assertNotEqual(t.NAME, self.reference["name"])
        self.assertEqual(self.lock["members"], self.reference["members"])
        self.assertEqual(self.lock["members"], sorted(self.digests))
        self.assertEqual(self.lock["status"], "REVIEW_REQUIRED")
        self.assertEqual(self.lock["default_exit"], 20)
        for key in ("flash_allowed", "boot_allowed", "target_tested", "release_allowed"):
            self.assertIs(self.lock[key], False)

    def test_same_images(self):
        for name in ("boot", "init_boot"):
            self.assertEqual(self.reference[name + "_sha256"], self.lock[name + "_sha256"])
            self.assertEqual(self.digests[name + ".img"], self.lock[name + "_sha256"])
        self.assertEqual(self.digests["boot.img"], ak.RECIPE)
        self.assertEqual(self.digests["init_boot.img"], b.STOCK_INIT)

    def test_template_and_review(self):
        self.assertEqual(t.INPUTS["template_artifact"], 17312679118)
        self.assertEqual(t.INPUTS["review_artifact"], 17844762322)
        self.assertEqual(t.INPUTS["review_sha256"],
                         json.loads((E / "r42a/ci.json").read_text())["artifacts"]["review"]["sha256"])
        self.assertEqual(t.INPUTS["template_sha256"],
                         json.loads(ak.HISTORY.read_text())["archives"]["343"]["actions_sha256"])

    def test_binding_and_entry(self):
        sh = ak.expand("anykernel410.sh.in", BOOT=ak.RECIPE, STOCK=b.STOCK_BOOT,
                       CLEAN=b.STOCK_INIT, BIND=t.INPUTS["lkm_binding"])
        self.assertNotIn(b"INIT_LKM=", sh)
        self.assertEqual(sh.count(b"INIT_LKM_BIND="), 1)
        self.assertEqual(sha(sh), self.digests["anykernel.sh"])
        self.assertIn(b"\nsetup_ak\ndump_boot\nwrite_boot\n", sh)
        entry = ak.expand("update-binary.in", CORE=self.digests[ak.CORE], SCRIPT=sha(sh),
                          BOOT=ak.RECIPE, CLEAN=b.STOCK_INIT)
        self.assertEqual(sha(entry), self.digests[ak.ENTRY])
        self.assertIn(b"BAKASU_EXPLICIT_B_REQUIRED", entry)

    def test_new_backup_paths_and_guards(self):
        self.assertNotIn("conv=excl", self.core)
        self.assertNotIn("mktemp -u", self.core)
        self.assertEqual(self.core.count("conv=nocreat,notrunc,fsync status=none"), 2)
        self.assertIn('mktemp "$AKHOME/prior-$1.XXXXXX"', self.core)
        self.assertIn("BACKUP_ID", self.core)
        self.assertIn("BACKUP_HASH", self.core)
        self.assertIn("LEGACY_AUTH", self.core)
        self.assertLess(self.core.index("R410 CHECK_OK | NO_FLASH"), self.core.index("AUTH_CONSUME"))
        self.assertIn("exit 20", self.core)

    def test_read_checker(self):
        sh = (t.LOCK.parent / "read410.sh").read_text()
        self.assertIn("pin49=" + self.lock["sha256"] + "\n", sh)
        self.assertIn(t.NAME, sh)
        for key in ("dodge-354.allow", "dodge-354-r410.allow", "dodge-r410:"):
            self.assertIn(key, sh)
            self.assertIn(key, self.core)

    def test_wrong_ota_range(self):
        with patch.object(fetch410.fetch37, "receive", return_value=b"!") as receive:
            with patch.object(fetch410, "build_opener"):
                with self.assertRaisesRegex(ValueError, "packed size"):
                    fetch410.read_init(fetch410.fetch37.URL)
                receive.assert_called_once()

    def test_damaged_review(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "review.zip"
            path.write_bytes(b"not the approved asset")
            with self.assertRaises(ValueError):
                t.reviewed_image(path)

    def test_wrong_image(self):
        with self.assertRaises(ValueError):
            t.restore(b"wrong", {})

    def test_unexpected_content(self):
        data = {"notice": b"original"}
        with self.assertRaises(ValueError):
            t.verify(ak.pack({"notice": b"modified"}), data)


if __name__ == "__main__":
    unittest.main()
