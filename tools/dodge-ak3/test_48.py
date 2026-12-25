"""R4.8 public regression suite, no images, private baseline or device needed."""
from base64 import b64decode
import io
import json
import struct
import sys
import unittest
import warnings
import zipfile

import boot48 as b
import exercise48 as sim
import package48 as p

E = b.E / "r48"
sys.path.insert(0, str(E))
import recovery48 as recovery


def load(name, parent=E):
    return json.loads((parent / (name + ".json")).read_text())


class Evidence(unittest.TestCase):
    def test_scope(self):
        for name in ("facts", "package", "envelope"):
            record = load(name)
            self.assertEqual(record.get("status", record.get("review")), "REVIEW_REQUIRED")
            for key in ("boot_allowed", "release_allowed"):
                self.assertIs(record[key], False)
        for key in ("phone_writes", "phone_reboot", "manager_invoked", "flash_allowed",
                    "independent_recovery_verified", "otg_flash_drive_tested"):
            self.assertIs(load("facts")[key], False)
        self.assertIs(load("package")["target_tested"], False)
        self.assertIs(load("package")["flash_allowed"], False)

    def test_original_diagnostics_still_open(self):
        d = b.E / "r42a"
        data = load("review", d)
        self.assertTrue(data["zram_builtin"])
        self.assertIs(data["zram_writeback_compiled"], False)
        for key in ("runtime_provider", "runtime_swap", "runtime_writeback"):
            self.assertIsNone(data[key])
        self.assertEqual(data["image"]["sha256"], load("envelope")["kernel_sha256"])
        checks = load("linked-report", d)["checks"]
        self.assertEqual((len(checks), sum(checks.values())), (56, 51))
        self.assertEqual(sorted(k for k, v in checks.items() if not v), data["strict_failed"])
        diag = load("diagnostic-review", d)
        self.assertEqual(int(diag["run"]), load("facts")["run"])
        self.assertEqual(list(diag["diagnostic_checks"].values()), [True] * 7)

    def test_header_and_envelope(self):
        env = load("envelope")
        self.assertEqual((env["boot_bytes"], env["payload_sha256"], env["kernel_sha256"]),
                         (b.av.SIZE, b.av.PAYLOAD, b.av.IMAGE))
        self.assertEqual(env["props"], b.PROPS)
        self.assertEqual((env["boot_flags"], env["rollback_index"]), (0, b.av.ROLLBACK))
        self.assertTrue(env["signature_verified"])
        self.assertIs(env["chain_key_matches"], False)
        self.assertFalse(env["boot_tested"])
        self.assertEqual(b.sha(env["public_pem"].encode()), env["public_pem_sha256"])
        self.assertNotIn("PRIVATE", env["public_pem"])
        child = b64decode(env["vbmeta_b64"], validate=True)
        self.assertEqual((child[:4], len(child)), (b"AVB0", env["vbmeta_bytes"]))
        footer = b64decode(env["footer_b64"], validate=True)
        self.assertEqual(len(footer), 64)
        self.assertEqual(struct.unpack_from(">4sIIQQQ", footer),
                         (b"AVBf", 1, 0, b.av.N, b.av.N, len(child)))

    def test_package_identity(self):
        pkg = load("package")
        self.assertEqual(pkg["boot_sha256"], p.RECIPE)
        self.assertEqual(pkg["boot_sha256"], load("envelope")["boot_sha256"])
        self.assertEqual(pkg["init_boot_sha256"], b.STOCK_INIT)
        self.assertEqual(pkg["bytes"], 20769542)
        self.assertEqual(pkg["sha256"], "529244e31b7a61a541526d4c46121cbdd3dac1de93fbcc89db8bdb7e5be1d4c6")
        self.assertEqual(pkg["members"], sorted((p.ENTRY, p.CORE, p.STUB, "LICENSE", "boot-public.pem",
                                                "anykernel.sh", "NOTICE.ru.txt", "boot.img", "init_boot.img")))
        self.assertEqual(pkg["default_exit"], 20)

    def test_real_state_and_model_are_distinct(self):
        facts = load("facts")
        self.assertEqual((facts["current"], facts["next"], facts["hal_merge"]), (1, 1, 0))
        self.assertEqual(facts["rows"], [dict(suffix="_a", bootable=False, successful=True),
                                         dict(suffix="_b", bootable=True, successful=True)])
        self.assertEqual(facts["selinux"], "Enforcing")
        self.assertIn("zram", facts["live_modules"])
        self.assertEqual(facts["download_init_matched"], "standalone")
        self.assertIs(facts["permit_seen"], False)
        self.assertTrue(facts["device_fd0_dup_of_fd9_seen"])
        self.assertIs(facts["device_fd9_inherited"], False)

    def test_file_replay_traces(self):
        for name, shell in (("dash", "/bin/dash"), ("mksh", "/system/bin/sh")):
            data = load(name)
            self.assertEqual(data["zip_sha256"], load("package")["sha256"])
            self.assertEqual(data["shell"], shell)
            self.assertIs(data["actual_manager"], False)
            self.assertIs(data["real_blocks"], False)
            rows = data["results"]
            self.assertEqual(len(rows), 42)
            self.assertEqual(sum(not row["writes"] for row in rows), 33)
            self.assertEqual([x["case"] for x in rows], list(sim.CASES))
            for row in rows:
                self.assertEqual((row["exit"], row["marker"], " ".join(row["writes"])),
                                 sim.CASES[row["case"]])
            self.assertEqual([x["case"] for x in rows if x["exit"] == 0], ["pair", "clean"])
            self.assertEqual([x["case"] for x in rows if x["exit"] == 20], ["check", "clean_check"])

    def test_recovery_scope(self):
        data = load("recovery")
        self.assertEqual(data["binary_sha256"], recovery.BINARY)
        self.assertEqual(data["entries"], 663)
        row, = data["fstabs"]["system/etc/recovery.fstab"]
        self.assertEqual(row[1:3], ["/storage/usbotg", "vfat"])
        self.assertTrue(data["markers"]["Choose from "])
        self.assertTrue(data["markers"][p.ENTRY])
        self.assertFalse(data["markers"]["Install Image"])
        self.assertIsNone(data["usb_media_seen"])
        self.assertFalse(data["offline_restore_proven"] or data["recovery_started"])
        self.assertIsNone(load("facts")["rom_recovery_source"]["exact_binary_build_relation"])


class NegativeAndFormatTests(unittest.TestCase):
    sample = {p.ENTRY: b"mock", "boot.img": b"sample"}

    def test_reject_other_kernel(self):
        with self.assertRaisesRegex(ValueError, "354"):
            b.plain(b"other")

    def test_reject_standalone_init(self):
        with self.assertRaisesRegex(ValueError, "OTA init_boot"):
            b.check(None, None, b"", b"", b"", b"", b"standalone")

    def test_reject_malformed_recovery(self):
        with self.assertRaisesRegex(ValueError, "recovery header"):
            recovery.inspect(io.BytesIO(b"short"))

    def test_reject_unsafe_substitution(self):
        with self.assertRaisesRegex(ValueError, "binding"):
            p.expand("anykernel.sh.in", BOOT="0" * 64 + "\ncommand")

    def test_reject_partial_substitution(self):
        with self.assertRaisesRegex(ValueError, "unexpected variable"):
            p.expand("anykernel.sh.in", BOOT=p.RECIPE)

    def test_canonical_compression(self):
        raw = p.pack(self.sample)
        self.assertEqual(p.verify(raw, self.sample)["sha256"], b.sha(raw))
        self.assertEqual(raw, p.pack(dict(reversed(list(self.sample.items())))))

    def test_changed_bytes(self):
        with self.assertRaisesRegex(ValueError, "member boot.img"):
            p.verify(p.pack(dict(self.sample, **{"boot.img": b"tamper"})), self.sample)

    def test_extra_file(self):
        with self.assertRaisesRegex(ValueError, "members"):
            p.verify(p.pack(dict(self.sample, modules=b"added")), self.sample)

    def test_duplicate_entry(self):
        f = io.BytesIO(p.pack(self.sample))
        with warnings.catch_warnings(), zipfile.ZipFile(f, "a") as z:
            warnings.simplefilter("ignore", UserWarning)
            z.writestr(p.ENTRY, b"other")
        with self.assertRaisesRegex(ValueError, "members"):
            p.verify(f.getvalue(), self.sample)

    def test_untracked_prefix(self):
        with self.assertRaisesRegex(ValueError, "noncanonical"):
            p.verify(b"extra" + p.pack(self.sample), self.sample)

    def test_untrusted_zip_not_executed(self):
        with self.assertRaisesRegex(ValueError, "unexpected ZIP"):
            sim.exercise(E / "package.json", sim.digest(E / "package.json"), "/bin/dash", ["check"])


if __name__ == "__main__":
    unittest.main()
