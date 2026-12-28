"""Contract checks without device I/O, manager binaries or ROM downloads."""
import json
import sys
import unittest
from unittest.mock import patch

import package412a as t
from package412a import HERE, E, ak, base, sha

sys.path.insert(0, str(E / "r412a"))
import observe412a


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock = json.loads(t.LOCK.read_text())
        cls.pre = (E / "r412a/read412a.sh").read_text()
        # Model only the installer edits here. The subsequent CI build verifies
        # the complete signed parent and the final ZIP against the receipts.
        cls.sample = {
            ak.CORE: (HERE / "core410.sh").read_bytes(),
            ak.ENTRY: b"old",
            "NOTICE.ru.txt": (HERE / "NOTICE410.ru.txt").read_bytes(),
            "anykernel.sh": ak.expand("anykernel410.sh.in", BOOT=ak.RECIPE,
                STOCK=ak.b.STOCK_BOOT, CLEAN=ak.b.STOCK_INIT, BIND=base.INPUTS["lkm_binding"]),
        }
        with patch.object(base, "verify", return_value=t.PARENT):
            cls.new = t.upgrade(cls.sample)
        cls.core = cls.new[ak.CORE].decode()

    def test_scope(self):
        self.assertEqual(self.lock["parent_zip_sha256"], t.PARENT["sha256"])
        self.assertEqual(self.lock["members"], t.PARENT["members"])
        old = t.PARENT["members_sha256"]
        new = self.lock["members_sha256"]
        self.assertEqual({name for name in old if new[name] != old[name]}, set(self.sample))
        for name in ("boot.img", "init_boot.img", "boot-public.pem"):
            self.assertEqual(old[name], new[name])
        for name in ("NOTICE.ru.txt", "anykernel.sh"):
            self.assertEqual(new[name], sha(self.new[name]))

    def test_wrong_parent(self):
        with patch.object(base, "verify", return_value=dict(t.PARENT, sha256="0" * 64)):
            with self.assertRaisesRegex(ValueError, "base ZIP"):
                t.upgrade(self.sample)

    def test_edits_must_be_unique(self):
        for text in (b"", b"aa"):
            with self.assertRaises(ValueError):
                t.once(text, b"a", b"b")

    def test_manager(self):
        for text in (self.core, self.pre, observe412a.render()):
            self.assertIn("versionCode:35354", text)
            self.assertIn(t.MANAGER["ksud_sha256"], text)
            self.assertIn(t.MANAGER["apk_sha256"], text)
            self.assertNotIn(t.OLD.decode(), text)
            self.assertIn("/lib/arm64/libksud.so", text)
            self.assertIn("/data/adb/ksud", text)
        self.assertEqual(self.core.count("  manager412a\n"), 2)
        self.assertLess(self.core.rindex("  manager412a\n"), self.core.index('mv "$permit48" consumed'))

    def test_permits(self):
        for suffix in ("", "-r410", "-r412a"):
            for text in (self.pre, self.core, observe412a.render()):
                self.assertIn("dodge-354" + suffix + ".allow", text)
        self.assertIn("permit48=/data/adb/ksu/dodge-354-r412a.allow", self.core)
        self.assertEqual(self.core.count("  no_legacy412a\n"), 3)
        self.assertIn('cmp -s expected "$permit48"', self.core)

    def test_dry_first(self):
        body = self.core.split("write_boot() {", 1)[1]
        seq = ["R412A CHECK_OK | NO_FLASH | no authorisation | intentional exit 20",
               "exit 20", "AUTH_BINDING", "  manager412a\n", "AUTH_CONSUME",
               'transfer48 "$AKHOME/init_boot.img"', 'transfer48 "$BOOTIMG"', "R412A PAIR_READBACK_OK"]
        self.assertEqual(sorted(seq, key=body.index), seq)
        self.assertEqual(self.lock["default_exit"], 20)
        self.assertEqual(self.lock["status"], "REVIEW_REQUIRED")
        for key in ("flash_allowed", "boot_allowed", "release_allowed", "target_tested"):
            self.assertIs(self.lock[key], False)

    def test_read_only(self):
        self.assertIn('pin49=' + self.lock["sha256"], self.pre.splitlines())
        self.assertEqual(self.lock["name"], t.NAME)
        for text in (self.pre, observe412a.render()):
            self.assertIn(t.NAME, text)
            self.assertNotRegex(text, r"(?m)^\s*(dd|reboot|rm|mv|touch|setprop|resetprop)\s")
        self.assertNotIn("READ_OK", observe412a.render())


if __name__ == "__main__":
    unittest.main()
