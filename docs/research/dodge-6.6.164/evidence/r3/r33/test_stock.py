#!/usr/bin/env python3
"""Small split-BTF controls. No kernel module loader, root or device needed."""
import unittest
from unittest.mock import patch
from struct import pack

import compare_btf as b


def section(types, strings):
    return pack("<HBBIIIII", 0xeb9f, 1, 0, 24, 0, len(types), len(types), len(strings)) + types + strings


class SplitControl(unittest.TestCase):
    def setUp(self):
        self.base = b"\0record\0field\0"
        self.data = section(pack("<IIIIII", 1, 4 << 24 | 1, 4, len(self.base), 1, 0), b"local\0")
        self.types = [None, (2, "", (2,)), (4, "struct marker", (3,)), (4, "struct nested", ())]

    def run_model(self, new):
        with patch.object(b, "btf_section", return_value=self.data):
            return b.check_module(b"", self.base, new, self.types, {"struct marker", "struct nested"})

    def test_identical_and_stop_at_first_struct(self):
        row = self.run_model(self.base)
        self.assertEqual(row, [2, 0, 0, [], ["struct marker"]])

    def test_different_name_can_still_validate(self):
        self.assertEqual(self.run_model(b"\0object\0field\0")[:3], [2, 1, 0])

    def test_offset_becomes_invalid(self):
        row = self.run_model(self.base + b"\0")
        self.assertEqual(row[:4], [2, 1, 1, [[len(self.base), "local", ""]]])

    def test_bad_stock_evidence_fails(self):
        self.base = b"\x001ecord\0field\0"
        with self.assertRaises(ValueError):
            self.run_model(self.base)

    def test_truncation(self):
        with self.assertRaises(ValueError):
            b.read_btf(self.data[:-1])

    def test_bitfield_offset_and_width(self):
        d = section(pack("<IIIIII", 1, 1 << 31 | 4 << 24 | 1, 4, 8, 1, 5 << 24 | 3), self.base)
        self.assertEqual(b.read_btf(d)[2]["struct record"], [(4, (("field", 3, 5),))])

    def test_equal_size_moved_member(self):
        a = {"struct A": [(8, (("x", 0, 0),))]}
        m = {"struct A": [(8, (("x", 32, 0),))]}
        self.assertEqual(b.compare_layouts(a, m)["different"]["struct A"], [8, 8, 1, ["x"]])
        self.assertEqual(b.compare_layouts(a, a)["different"], {})


if __name__ == "__main__":
    unittest.main()
