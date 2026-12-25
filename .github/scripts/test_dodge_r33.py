#!/usr/bin/env python3
"""R3.3 probes use archived public inputs and synthetic images, never a device."""
import struct
import subprocess as sp
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import dodge_r33 as r


def fixture(d):
    symbols = {"_text": 0x4000, "system_certificate_list": 0x4100,
               "system_certificate_list_size": 0x4108, "module_cert_size": 0x4110}
    elf, image = d / "vmlinux", d / "Image"
    raw = bytearray(512)
    raw[56:60] = b"ARM\x64"
    struct.pack_into("<8sQQ", raw, 256, b"example!", 8, 8)
    image.write_bytes(raw)
    hdr = bytearray(256)
    hdr[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<H", hdr, 18, 183)
    struct.pack_into("<Q", hdr, 32, 64)
    struct.pack_into("<HH", hdr, 54, 56, 1)
    struct.pack_into("<II6Q", hdr, 64, 1, 4, 256, 0x4000, 0x4000, 512, 512, 256)
    elf.write_bytes(hdr + raw)
    return elf, image, symbols


class Certificates(unittest.TestCase):
    def test_va_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(r.linked_bytes(*fixture(Path(d))), (b"example!", 8))

    def test_image_changes(self):
        with tempfile.TemporaryDirectory() as d:
            for index in (56, 256, 264, 272):
                elf, image, symbols = fixture(Path(d))
                data = bytearray(image.read_bytes())
                data[index] ^= 1
                image.write_bytes(data)
                with self.assertRaises(ValueError):
                    r.linked_bytes(elf, image, symbols)

    def test_bad_address(self):
        with tempfile.TemporaryDirectory() as d:
            elf, image, symbols = fixture(Path(d))
            symbols["module_cert_size"] += 512
            with self.assertRaises(ValueError):
                r.linked_bytes(elf, image, symbols)

    def test_real_der(self):
        # Ephemeral test only. No private material enters the workspace.
        der = sp.run(["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-x509",
                      "-keyout", "/dev/null", "-outform", "DER", "-subj", "/CN=test"],
                     check=True, capture_output=True).stdout
        block = der + bytes(-len(der) % 8)
        row = r.certs(block, len(block), der, b"")
        self.assertEqual(row["certificates"][0]["der_sha256"], r.sha(der))
        self.assertFalse(row["stock_der_in_list"])
        with patch.object(r, "STOCK_SPKI", row["certificates"][0]["spki_sha256"]):
            self.assertTrue(r.certs(block, len(block), der, b"")["stock_spki_in_list"])

    def test_padding_preserved(self):
        a, b = b"\x30\x82\0\x01x", b"\x30\x82\0\x04word"
        with patch.object(r, "public_fingerprints", return_value={"der_sha256": "x", "spki_sha256": "y"}):
            self.assertEqual(r.certs(a + bytes(3) + b, 8, a, b)["unreachable_extra_bytes"], 8)
            self.assertEqual(r.certs(b + a, 8, b, a)["unreachable_extra_bytes"], 0)

    def test_reject_inconsistent(self):
        for raw in (b"", b"\x30\x82\0\x08x", b"not DER"):
            with self.assertRaises(ValueError):
                r.certs(raw.ljust(8, b"\0"), 8, raw, b"")
        with self.assertRaises(ValueError):
            r.certs(b"\xff" * 8, 8, b"wrong", b"")


class Baseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        path = cls.root / "vmlinux.symvers"
        path.write_bytes(r.ref("350/vmlinux.symvers.xz"))
        cls.table = r.symvers(path)
        gen = cls.root / "include/generated"
        gen.mkdir(parents=True)
        for k in ("protected_exports", "unprotected"):
            name = "gki_module_" + k + ".h"
            (gen / name).write_bytes((r.R3 / "350" / name).read_bytes())
        cls.checks = r.ref("350/reports.json")["linked-report.json"]["checks"]

    def test_actual_requests(self):
        rows = r.first_requests(self.root, self.table)
        self.assertTrue(all(v["static_clear_both_hypotheses"] for v in rows.values()))
        self.assertEqual(rows["6lowpan.ko"]["closure_import_names"], 29)
        self.assertEqual(rows["msm_sysstats.ko"]["closure_import_names"], 298)
        self.assertEqual(len(rows["msm_sysstats.ko"]["already_in_early_set"]), 9)

    def test_dependency_crc_namespace_and_missing(self):
        for mode in ("missing", "crc", "namespace"):
            t = {n: list(v) for n, v in self.table.items()}
            if mode == "missing":
                del t["module_layout"]
            elif mode == "crc":
                t["module_layout"][0] = "0x00000000"
            else:
                t["module_layout"].append("UNDECLARED")
            self.assertFalse(any(v["static_clear_both_hypotheses"] for v in
                                 r.first_requests(self.root, t).values()))

    def test_baseline_strict(self):
        s = r.classify(self.checks, {}, True)
        self.assertEqual(set(s["repeated_343_differences"]), r.OLD)
        self.assertEqual(set(s["isolated_provider_conflict"]), r.PAIR)
        self.assertFalse(s["unclassified"])

    def test_mixed_failure(self):
        s = r.classify(dict(self.checks, tty_xhci_gpl_crc=False), {"config": {"k": 1}}, False)
        self.assertEqual(set(s["unclassified"]), r.OLD | r.PAIR | {"tty_xhci_gpl_crc"})

    def test_missing_check(self):
        s = r.classify({k: v for k, v in self.checks.items() if k != "unique_zsmalloc"}, {}, True)
        self.assertEqual(s["absent_checks"], ["unique_zsmalloc"])


if __name__ == "__main__":
    unittest.main()
