#!/usr/bin/env python3
"""Negative and positive controls on the archived inputs, without a kernel build."""
import copy
import lzma
import unittest

from check_352 import HERE, PM, load, verify_changes
from zram_link import display_probe, require_config


class ReplayControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pm = load(HERE.parent / "r34/pm.json")["sources_37_351"]
        cls.expected = {p: [["100644", cls.pm[p][1]], ["100644", cls.pm[p][0]]] for p in PM}
        cls.cfg = lzma.decompress((HERE.parent / "350/kernel.config.xz").read_bytes()).decode()

    def test_pair(self):
        verify_changes(self.pm, self.expected)

    def test_only_one_changed(self):
        for p in PM:
            with self.subTest(p=p), self.assertRaises(ValueError):
                verify_changes(self.pm, {p: self.expected[p]})

    def test_unrelated_change(self):
        with self.assertRaises(ValueError):
            verify_changes(self.pm, dict(self.expected, extra=[]))

    def test_wrong_mode_or_hash(self):
        for p in PM:
            for side in range(2):
                for i, bad in enumerate(("120000", "0" * 64)):
                    delta = copy.deepcopy(self.expected)
                    delta[p][side][i] = bad
                    with self.subTest(p=p, side=side, i=i), self.assertRaises(ValueError):
                        verify_changes(self.pm, delta)

    def test_known_off(self):
        require_config(self.cfg)

    def test_unknown_or_contradictory(self):
        off = "# CONFIG_ZRAM_WRITEBACK is not set"
        for value in ("", "CONFIG_ZRAM_WRITEBACK=y", "CONFIG_ZRAM_WRITEBACK=n", off + "\n" + off,
                      off + "\nCONFIG_ZRAM_WRITEBACK=y"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "explicit"):
                require_config(self.cfg.replace(off, value))

    def test_cannot_drop_swap_or_crypto(self):
        for flag in ("SWAP", "ZRAM", "ZSMALLOC", "ZRAM_MULTI_COMP", "CRYPTO_LZ4K", "CRYPTO_LZ4KD"):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                require_config(self.cfg.replace("CONFIG_" + flag + "=y", "CONFIG_" + flag + "=m"))

    def test_unreviewed_host_code_rejected(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            display_probe(b"")


if __name__ == "__main__":
    unittest.main()
