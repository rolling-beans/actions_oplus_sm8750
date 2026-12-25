"""Offline checks for #37 extraction and R4.4 observations."""
import bz2
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import compare44 as c
import fetch37 as f

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


state = read("state.json")
prior = read("../r41/device/state.json")
compare = read("comparison.json")
sf = state["sourceforge"]


class Receipt(unittest.TestCase):
    def test_pins(self):
        ranges = read("../../r3/r34/recovery.json")
        stock = read("../r41/originals.json")
        self.assertEqual(sf["ota"], f.URL)
        self.assertEqual(set(f.PARTS), {"boot", "init_boot"})
        self.assertEqual(sum(it[1] for it in f.PARTS.values()), sf["range_bytes"])
        for name, (start, n, packed, raw, xz, bz) in f.PARTS.items():
            size = f.BLOCK * (len(xz) + len(bz))
            self.assertEqual(n, sum(xz + bz))
            self.assertEqual(ranges[name], dict(first=start, n=n, ops=len(xz + bz),
                                               packed_sha256=packed, raw_sha256=raw, raw_size=size))
            self.assertEqual((raw, size), (stock[name]["sha256"], stock[name]["bytes"]))
            self.assertEqual(raw, prior["virtual_ab"]["installation_sha256"][name])

    def test_slots(self):
        for key in ("current", "active_next", "number", "slots", "merge"):
            self.assertEqual(state["boot_control"][key], prior["boot_control"][key])
        self.assertTrue(state["boot_control"]["getters_equal"])
        snapshots = state["virtual_ab"]["snapshot_prefix_state_1"]
        self.assertEqual(set(snapshots), set(prior["virtual_ab"]["snapshots"]))
        self.assertEqual(len(snapshots), 7)
        self.assertFalse(state["virtual_ab"]["target_boot_confirmed"])

    def test_outstanding(self):
        for key in ("boot_allowed", "release_allowed", "phone_mode_changed", "phone_writes"):
            self.assertFalse(state[key])
        self.assertFalse(any(state["pending"].values()))

    def test_stored_vs_running(self):
        for key in ("kernel", "gnu_build_id", "btf_sha256", "ikconfig_sha256"):
            self.assertEqual(state["running_a"][key], prior["running_a"][key])
        self.assertEqual(state["stored_a"]["kernel_sha256"], prior["stored_a"]["boot"]["kernel_sha256"])
        for name, record in state["stored_b"]["physical"].items():
            self.assertEqual(record, prior["stored_b"]["physical"][name])
        self.assertEqual(state["stored_b"]["stock_release"], prior["autoload"]["vpnhide_fallback_release"])
        init = state["stored_b"]["init_boot"]
        self.assertFalse(init["original"])
        self.assertTrue(init["only_kernelsu"] and init["init_real_matches"])
        self.assertEqual(init["module_bytes"], prior["stored_b"]["init_boot"]["modules"][0]["bytes"])

    def test_distinct_sources(self):
        names = sf["catalog_sha256"]
        self.assertEqual(names["boot"], f.PARTS["boot"][3])
        self.assertNotEqual(names["recovery"], state["stored_b"]["physical"]["recovery"]["sha256"])
        self.assertNotEqual(names["init_boot"], f.PARTS["init_boot"][3])
        self.assertEqual((c.OTA, c.SF), (f.PARTS["init_boot"][3], names["init_boot"]))
        self.assertEqual([compare["images"][i]["sha256"] for i in ("ota", "standalone")], [c.OTA, c.SF])

    def test_descriptor_and_cpio(self):
        binding = read("../r43/stock.json")["binding"]
        self.assertEqual(binding["vbmeta_sha256"], c.TOP)
        self.assertEqual(binding["init_boot_hash_verified_bytes"], compare["covered"])
        a, b = [compare["images"][i] for i in ("ota", "standalone")]
        self.assertTrue(a["matches_descriptor"])
        self.assertFalse(b["matches_descriptor"])
        self.assertEqual(a["init_sha256"], b["init_sha256"])
        self.assertEqual(len(compare["cpio_offsets"]), 8)
        self.assertEqual(compare["modes_ota_then_standalone"],
                         {"dev/" + n: ["0o20755", "0o20644"] for n in ("console", "null", "kmsg", "urandom")})
        with self.assertRaises(ValueError):
            c.descriptor(b"not vbmeta")


class Transport(unittest.TestCase):
    def reply(self, body=b"123", code=206):
        r = io.BytesIO(body)
        r.status = code
        r.headers = {"Content-Range": f"bytes 5-7/{f.ZIP_BYTES}"}
        return r

    def test_exact_slice(self):
        self.assertEqual(f.receive(self.reply(), "5-7", 3), b"123")

    def test_full_response_refused_before_read(self):
        r = self.reply(code=200)
        with self.assertRaisesRegex(ValueError, "206"):
            f.receive(r, "5-7", 3)
        self.assertEqual(r.tell(), 0)

    def test_wrong_range_or_encoding(self):
        for k, v in (("Content-Range", "bytes 5-7/8"), ("Content-Encoding", "gzip")):
            r = self.reply()
            r.headers[k] = v
            with self.assertRaisesRegex(ValueError, k):
                f.receive(r, "5-7", 3)

    def test_short_or_long(self):
        for data in (b"12", b"1234"):
            with self.assertRaisesRegex(ValueError, "range size"):
                f.receive(self.reply(data), "5-7", 3)

    def test_downgrade(self):
        with self.assertRaisesRegex(ValueError, "redirect"):
            f.TLSOnly().redirect_request(None, None, 302, "", {}, "http://example.org/")


class Extraction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.out = self.work / "new"
        self.zip = self.work / "ota.zip"
        x, y = lzma.compress(b"a"*64), bz2.compress(b"b"*64)
        self.data = x + y
        self.raw = b"a"*64 + b"b"*64
        body = b"abc" + self.data * 2
        self.zip.write_bytes(body)
        self.parts = {name: (3 + n*len(self.data), len(self.data), sha256(self.data).hexdigest(),
                             sha256(self.raw).hexdigest(), (len(x),), (len(y),))
                      for n, name in enumerate(("boot", "init_boot"))}
        p = patch.multiple(f, PARTS=self.parts, BLOCK=64, ZIP_BYTES=len(body),
                           ZIP_HASH=sha256(body).hexdigest())
        p.start()
        self.addCleanup(p.stop)
        download = patch.object(f, "download", side_effect=AssertionError("network"))
        download.start()
        self.addCleanup(download.stop)
        capture = redirect_stdout(io.StringIO())
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def test_local_zip(self):
        f.run(self.out, self.zip)
        f.verify(self.out)
        for name in self.parts:
            self.assertEqual((self.out / (name+".img")).read_bytes(), self.raw)

    def test_wrong_zip(self):
        self.zip.write_bytes(b"X"*f.ZIP_BYTES)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            f.run(self.out, self.zip)
        self.assertFalse(self.out.exists())

    def test_corrupt_packed(self):
        with self.assertRaisesRegex(ValueError, "packed SHA"):
            list(f.blocks("boot", b"x"*len(self.data)))

    def test_bad_second_raw_no_files(self):
        start, n, digest, _, xz, bz = self.parts["init_boot"]
        self.parts["init_boot"] = (start, n, digest, "0"*64, xz, bz)
        with self.assertRaisesRegex(ValueError, "init_boot raw"):
            f.run(self.out, self.zip)
        self.assertFalse(self.out.exists())

    def test_no_overwrite(self):
        self.out.mkdir()
        (self.out / "boot.img").write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "NEW"):
            f.run(self.out)
        self.assertEqual((self.out / "boot.img").read_bytes(), b"keep")

    def test_no_dangling_link(self):
        self.out.symlink_to(self.work / "missing")
        with self.assertRaisesRegex(ValueError, "NEW"):
            f.run(self.out)

    def test_swapped_or_changed_file(self):
        f.run(self.out, self.zip)
        (self.out / "init_boot.img").write_bytes(b"x"*128)
        with self.assertRaisesRegex(ValueError, "init_boot.img SHA"):
            f.verify(self.out)


if __name__ == "__main__":
    unittest.main()
