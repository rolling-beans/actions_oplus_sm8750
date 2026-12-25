"""Read-only controls for the exact review receipts, ELF notes, IKCONFIG and pair of files."""
import gzip
from pathlib import Path
import struct
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo

import check_354 as c
import image_identity as ident


class Binary(unittest.TestCase):
    def setUp(self):
        marker = struct.pack("<3I", 4, 20, 3) + b"GNU\0"
        self.btf = struct.pack("<HBB5I", 0xeb9f, 1, 0, 24, 0, 0, 0, 1) + b"\0"
        self.key = bytes(range(20))
        self.earlier = (marker + b"x"*20)*2
        a = struct.pack("<3I8sI", 6, 1, 0x100, b"Linux", 0)
        b = struct.pack("<3I8sI", 6, 4, 0x101, b"Linux", 1)
        self.head = self.earlier + a + b + marker
        self.raw = self.head + self.key + self.btf
        self.off = b"# CONFIG_ZRAM_WRITEBACK is not set"
        self.cfg = (b'CONFIG_BUILD_SALT=""\nCONFIG_LTO=y\nCONFIG_LTO_CLANG_THIN=y\n'
                    b'CONFIG_ZRAM=y\nCONFIG_ZSMALLOC=y\nCONFIG_SWAP=y\nCONFIG_HZ=250\n'
                    b'CONFIG_ZRAM_DEF_COMP="lzo-rle"\n' + self.off + b"\n")

    def test_select_kernel_note(self):
        info = ident.notes_at_btf(self.raw, self.btf)
        self.assertEqual(info["gnu_candidates"], [0, 36, 120])
        self.assertEqual(info["gnu_note_offset"], 120)
        self.assertEqual(info["gnu_build_id"], self.key.hex())

    def test_no_fallback_to_first(self):
        with self.assertRaisesRegex(ValueError, "notes before BTF"):
            ident.notes_at_btf(self.earlier + self.btf, self.btf)

    def test_wrong_salt(self):
        with self.assertRaisesRegex(ValueError, "notes before BTF"):
            ident.notes_at_btf(self.raw.replace(b"Linux", b"linux", 1), self.btf)

    def test_unaligned(self):
        with self.assertRaisesRegex(ValueError, "notes before BTF"):
            ident.notes_at_btf(b"!" + self.raw, self.btf)

    def test_empty_id(self):
        with self.assertRaisesRegex(ValueError, "GNU build ID"):
            ident.notes_at_btf(self.head + bytes(20) + self.btf, self.btf)

    def test_duplicate_btf(self):
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            ident.notes_at_btf(self.raw*2, self.btf)

    def test_literals(self):
        cmd = b"alpha module_blacklist=zram,zsmalloc"
        area = b"\0"+cmd+b"\0"
        n = len(area)
        bounds = dict(sections={".text": dict(offset=0, file_bytes=n),
                                ".data": dict(offset=n, file_bytes=n)})
        self.assertEqual(ident.cmdline_copies(area*2, cmd, bounds), {".text": 1, ".data": n+1})
        for bad in (area, area*3, area + area.replace(b"alpha", b"delta"), area*2+b"module_blacklist="):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                ident.cmdline_copies(bad, cmd, bounds)
        bounds["sections"][".data"]["offset"] = 2*n
        with self.assertRaisesRegex(ValueError, "command line section"):
            ident.cmdline_copies(area*2, cmd, bounds)

    def test_short_btf(self):
        with self.assertRaisesRegex(ValueError, "BTF size"):
            ident.notes_at_btf(self.raw, self.btf[:-1])

    @staticmethod
    def encoded(cfg):
        return b"IKCFG_ST" + gzip.compress(cfg) + b"IKCFG_ED"

    def test_disabled(self):
        seen = ident.ikconfig(self.encoded(self.cfg), self.cfg)
        self.assertEqual(seen["raw"], ident.entry(self.cfg))

    def test_state_required(self):
        for state in (b"", b"CONFIG_ZRAM_WRITEBACK=y", self.off + b"\n" + self.off,
                      self.off + b"\nCONFIG_ZRAM_WRITEBACK=y"):
            cfg = self.cfg.replace(self.off, state)
            with self.subTest(state=state), self.assertRaisesRegex(ValueError, "WRITEBACK|writeback"):
                ident.ikconfig(self.encoded(cfg), cfg)

    def test_stale_config(self):
        with self.assertRaisesRegex(ValueError, "IKCONFIG"):
            ident.ikconfig(self.encoded(self.cfg+b"\n"), self.cfg)

    def test_marker(self):
        with self.assertRaisesRegex(ValueError, "IKCONFIG"):
            ident.ikconfig(self.encoded(self.cfg)[:-1], self.cfg)

    def test_second_header(self):
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            ident.ikconfig(self.encoded(self.cfg)*2, self.cfg)

    def test_banners(self):
        versions = c.load(c.PREV / "versions.json")
        cc = (versions["cc"] + ", " + versions["ld"].split(" (compatible")[0]).encode()
        common = b" (runner@dodge-builder) (" + cc + b") "
        proc = b"%s version %s" + common + b"%s\n\0"
        start = b"Linux version " + ident.RELEASE + common
        weak = start + b"# SMP PREEMPT \n\0"
        final = start + b"#1 SMP PREEMPT Fri Dec 25 10:00:00 UTC 2026\n\0"
        data = proc + final + weak
        self.assertEqual(ident.banners(data)["array_sizes"], [369, 409, 438])
        for bad in (data+weak, proc+weak+weak, data.replace(b"dodge", b"other"), proc+final):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                ident.banners(bad)


class Archive(unittest.TestCase):
    def extract(self, path="Image", mode=0o100644, current=True):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            src = folder / "test.zip"
            with ZipFile(src, "x") as archive:
                for name in (path, "review.json"):
                    info = ZipInfo(name)
                    info.external_attr = mode << 16
                    archive.writestr(info, b"one")
            raw = src.read_bytes()
            meta = dict(bytes=len(raw), sha256=c.digest(raw) if current else "0" * 64)
            return c.unpack_review(src, meta, folder / "data")

    def test_paths(self):
        with self.assertRaisesRegex(ValueError, "review names"):
            self.extract("../Image")

    def test_links(self):
        with self.assertRaisesRegex(ValueError, "regular files"):
            self.extract(mode=0o120777)

    def test_digest(self):
        with self.assertRaisesRegex(ValueError, "review ZIP SHA-256"):
            self.extract(current=False)

    def test_file_pair(self):
        self.assertEqual(self.extract(), {k: c.entry(b"one") for k in ("Image", "review.json")})


class Receipts(unittest.TestCase):
    def setUp(self):
        self.ci, self.report, self.fp = [c.load(c.HERE / n) for n in ("ci.json", "review.json", "identity.json")]

    def reject(self, msg):
        with self.assertRaisesRegex(ValueError, msg):
            c.controls(self.ci, self.report, self.fp)

    def test_review(self):
        c.controls(self.ci, self.report, self.fp)

    def test_attempt(self):
        self.ci["run"]["attempt"] += 1
        self.reject("identity")

    def test_status(self):
        self.ci["run"]["conclusion"] = "success"
        self.reject("CI status")

    def test_no_capture(self):
        self.ci["job"]["steps"] = [s for s in self.ci["job"]["steps"] if s["number"] != 50]
        self.reject("steps")

    def test_new_fields(self):
        self.ci["log_extract"]["field_lengths"][1][-1] += 2
        self.reject("fields")

    def test_archive_binding(self):
        self.ci["artifacts"]["review"]["entries"]["Image"]["size"] += 1
        self.reject("Image identity")

    def test_other_job(self):
        self.report["identity"]["run"] = "51764166431"
        self.reject("identity")

    def test_permission(self):
        self.report["boot_allowed"] = True
        self.reject("scope")

    def test_incomplete_gate(self):
        self.report["strict_failed"].pop()
        self.reject("strict failures")

    def test_wrong_cert(self):
        self.fp["module_cert"]["spki_sha256"] = c.r42.diag.STOCK_SPKI
        self.reject("DER")

    def test_runtime_cannot_be_inferred(self):
        self.report["runtime_writeback"] = False
        self.reject("runtime")

    def test_id_misaligned(self):
        self.fp["notes"]["gnu_note_offset"] -= 4
        self.reject("GNU note")

    def test_btf_binding(self):
        self.fp["notes"]["btf"]["sha256"] = "0"*64
        self.reject("GNU note")

    def test_section_end(self):
        self.fp["bounds"]["sections"][".data"]["file_bytes"] -= 1
        self.reject("image bounds")

    def test_cmdline_copies(self):
        self.fp["compiled_cmdline_offsets"][".data"] = self.fp["compiled_cmdline_offsets"][".text"]
        self.reject("cmdline sections")

    def test_ram_is_not_file_size(self):
        self.fp["bounds"]["memory_bytes"] = self.fp["bounds"]["file_bytes"]
        self.reject("image bounds")


if __name__ == "__main__":
    unittest.main()
