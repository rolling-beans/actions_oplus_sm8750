#!/usr/bin/env python3
"""Offline controls. Uses no device and no live partition paths."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import recovery

HERE = Path(__file__).resolve().parent
R3 = HERE.parents[1] / "r3"


def read(path):
    return json.loads(path.read_bytes())


def entry(name, mode=0o40755, data=b""):
    name = name.encode() + b"\0"
    fields = [0, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name), 0]
    header = b"070701" + "".join("%08x" % k for k in fields).encode() + name
    return header + bytes(-len(header) % 4) + data + bytes(-len(data) % 4)


class StockTests(unittest.TestCase):
    def test_inventory(self):
        actual = read(HERE / "originals.json")
        reference = read(R3 / "preboot/ota.json")["partitions"]
        independent = read(R3 / "r34/recovery.json")
        self.assertEqual(len(actual), 9)
        self.assertEqual(set(actual), {k for k, v in reference.items() if v["complete"]})
        for name, row in actual.items():
            for field in ("sha256", "bytes"):
                self.assertEqual(row[field], reference[name][field])
        self.assertEqual(len(independent), 7)
        for name, row in independent.items():
            self.assertEqual((row["raw_sha256"], row["raw_size"]),
                             (actual[name]["sha256"], actual[name]["bytes"]))

    def test_original_headers(self):
        actual = read(HERE / "originals.json")
        previous = read(R3 / "preboot/boot.json")
        for part in ("boot", "init_boot"):
            row = actual[part]
            self.assertEqual(row["header"], 4)
            self.assertTrue(row["empty_cmdline"])
            for name in ("kernel", "ramdisk"):
                self.assertEqual(row[name], previous[part][name + "_size"])
        self.assertEqual(actual["init_boot"]["unique_paths"], previous["init_boot"]["cpio"])
        self.assertEqual(actual["init_boot"]["modules"], [])

    def test_empty_directory_repeat(self):
        data = entry("dev") * 2 + entry("TRAILER!!!")
        self.assertEqual(list(recovery.cpio(data)), ["dev"])

    def test_duplicate_file(self):
        with self.assertRaisesRegex(ValueError, "conflicting"):
            recovery.cpio(entry("init", 0o100755) * 2 + entry("TRAILER!!!"))

    def test_bad_trailer_or_length(self):
        for raw in (entry("dev")[:-1], entry("TRAILER!!!") + b"hidden"):
            with self.assertRaises(ValueError):
                recovery.cpio(raw)

    def test_regular_and_sha(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "test.img").write_bytes(b"ok")
            ref = {"test": {"bytes": 2, "sha256": sha256(b"ok").hexdigest()}}
            self.assertEqual(recovery.verify(root, ref), ref)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                recovery.verify(root, {"test": {"bytes": 2, "sha256": "0"*64}})
            (root / "alias.img").symlink_to("test.img")
            with self.assertRaisesRegex(ValueError, "file or size"):
                recovery.verify(root, {"alias": ref["test"]})


if __name__ == "__main__":
    unittest.main()
