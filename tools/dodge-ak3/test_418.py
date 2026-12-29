"""Offline R4.18 contract tests, no network, signing or Android access."""
import json
from pathlib import Path
import tempfile
import unittest

import package418 as p
from package418 import ak, boot, HERE, ROOT, E, PRIOR, TARGET


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock = json.loads((ROOT / "package.json").read_bytes())
        cls.receipt = json.loads((ROOT / "envelope.json").read_bytes())
        cls.core = (HERE / "core418.sh").read_bytes()
        cls.script = ak.expand("anykernel418.sh.in", BOOT=TARGET, PRIOR=PRIOR, CLEAN=boot.STOCK_INIT)
        cls.entry = ak.expand("update-binary418.in", BOOT=TARGET,
                              SCRIPT=ak.sha(cls.script), CORE=cls.lock["members_sha256"][ak.CORE])
        cls.sample = dict.fromkeys(cls.lock["members_sha256"], b"")
        cls.sample.update({ak.ENTRY: cls.entry, "anykernel.sh": cls.script, ak.CORE: cls.core})

    def test_scope(self):
        p.audit(self.sample)
        self.assertEqual(self.lock["write_targets"], ["boot_b"])
        self.assertEqual(self.lock["repair_targets"], ["boot_b"])
        self.assertEqual(self.lock["default_exit"], 20)
        self.assertEqual(self.lock["status"], "REVIEW_REQUIRED")
        for key in ("target_tested", "flash_allowed", "boot_allowed", "release_allowed"):
            self.assertIs(self.lock[key], False)

    def test_boot_only(self):
        self.assertNotEqual(PRIOR, TARGET)
        self.assertEqual(self.receipt["boot_sha256"], TARGET)
        self.assertEqual(self.lock["members_sha256"]["boot.img"], TARGET)
        self.assertEqual(self.lock["prior_boot_sha256"], PRIOR)
        self.assertEqual(self.lock["required_init_boot_sha256"], boot.STOCK_INIT)
        self.assertNotIn("init_boot.img", self.lock["members_sha256"])
        with self.assertRaises(ValueError):
            p.audit(dict(self.sample, **{"init_boot.img": b"invalid"}))

    def test_entry(self):
        for key in (ak.ENTRY, "anykernel.sh"):
            self.assertEqual(ak.sha(self.sample[key]), self.lock["members_sha256"][key])
        self.assertIn(b'"$1:$2:$4" = 3:1:b', self.entry)
        self.assertEqual(self.entry.count(b"unpack48 boot.img "), 1)

    def test_source_pins(self):
        r = json.loads((E / "r417a/run.json").read_bytes())["artifacts"]["review"]
        self.assertEqual((r["id"], r["size_in_bytes"], r["digest"][7:]), p.SOURCES["review"])
        old = json.loads((E / "r412a/package.json").read_bytes())
        self.assertEqual((old["bytes"], old["sha256"]), p.SOURCES["parent"][1:])
        self.assertEqual(old["boot_sha256"], PRIOR)
        self.assertEqual(old["init_boot_sha256"], boot.STOCK_INIT)

    def test_live_identity(self):
        old = json.loads((E / "r42a/identity.json").read_bytes())["notes"]
        new = json.loads((E / "r417a/result.json").read_bytes())["identity"]["notes"]
        for key in ("btf", "note_sequence"):
            self.assertIn(old[key]["sha256"].encode(), self.core)
            self.assertNotIn(new[key]["sha256"].encode(), self.core)
        self.assertIn(b"UNEXPECTED_LKM_OR_UNREADABLE", self.core)

    def test_approval(self):
        for suffix in ("", "-r410", "-r412a"):
            self.assertIn(("dodge-354" + suffix + ".allow").encode(), self.core)
        self.assertIn(b"dodge-356-r418.allow", self.core)
        self.assertIn(b"$zip48 $id418 $BOOT_OLD $BOOT_NEW $INIT_CLEAN", self.core)
        body = self.core.split(b"write_boot() {", 1)[1]
        tokens = [b"baseline418", b"verify_prior418", b"R418 CHECK_OK", b"exit 20",
                  b"AUTH_BINDING", b"AUTH_CONSUME", b"AUTH_REAPPEARED",
                  b'same48 "$devinit48" "$INIT_CLEAN"', b'transfer418 "$BOOTIMG"',
                  b"INIT_CHANGED", b"BOOT_READBACK_OK"]
        self.assertEqual(sorted(tokens, key=body.index), tokens)
        self.assertEqual(body.count(b"  baseline418\n"), 3)
        self.assertEqual(self.core.count(b'transfer418 "$prior418"'), 1)

    def test_manager(self):
        old = json.loads((E / "r412a/package.json").read_bytes())
        for key in ("manager_apk_sha256", "ksud_sha256"):
            self.assertIn(old[key].encode(), self.core)
        self.assertIn(b"versionCode:35354", self.core)

    def test_negative_destinations(self):
        for bad in (b"$devinit48", b"$2", b"/dev/block/by-name/boot_a"):
            clone = self.sample.copy()
            clone[ak.CORE] = self.core.replace(b'of="$devboot48"', b'of="' + bad + b'"')
            with self.assertRaises(ValueError):
                p.audit(clone)

    def test_negative_init_check(self):
        clone = self.sample.copy()
        clone[ak.CORE] = self.core.replace(b'same48 "$devinit48" "$INIT_CLEAN"', b":")
        with self.assertRaises(ValueError):
            p.audit(clone)

    def test_foreign_zip(self):
        with tempfile.TemporaryDirectory() as work:
            for kind in ("review", "parent"):
                item = Path(work) / kind
                item.write_bytes(b"other")
                with self.assertRaises(ValueError):
                    p.read_zip(item, kind, [])

    def test_avb(self):
        self.assertEqual(self.receipt["kernel_sha256"], boot.IMAGE)
        self.assertEqual(self.receipt["rollback_index"], boot.av.ROLLBACK)
        self.assertEqual(self.receipt["boot_flags"], 0)
        self.assertTrue(self.receipt["signature_verified"])
        self.assertFalse(self.receipt["chain_key_matches"])
        self.assertFalse(self.receipt["boot_allowed"])
        with self.assertRaises(ValueError):
            p.restore(b"wrong Image", self.receipt)


if __name__ == "__main__":
    unittest.main()
