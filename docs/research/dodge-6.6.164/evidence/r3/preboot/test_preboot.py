#!/usr/bin/env python3
"""Regression tests. All substitutions live in memory only."""
import unittest
from unittest.mock import patch

import check_preboot as p

CASES = (
    ("review", ("runtime_writeback",), "n", "no inference"),
    ("review", ("release_allowed",), True, "no inference"),
    ("boot", ("vendor_boot", "cmdline"), "module_blacklist=", "vendor bootconfig"),
    ("cms", ("files", "zram.ko"), "0" * 64, "stock CMS inventory"),
    ("verity", ("vendor", "matched_root"), False, "vendor"),
    ("vendor-loader", ("first_fail", "ready"), True, "first_fail"),
    ("gki-loader", ("both_blocked", "pair_calls", "zram"), 1, "EPERM"),
    ("selinux", ("allowed", "u:r:vendor_modprobe:s0 u:object_r:vendor_modprobe_prop:s0 "
                 "property_service set"), 0, "SELinux"),
    ("ota", ("selected", "vendor:/lib/modules", "sha256"), "0" * 64, "lib/modules"),
)


class Records(unittest.TestCase):
    def test_retained(self):
        p.main()

    def test_counterexamples(self):
        original = p.read
        for name, keys, value, reason in CASES:
            def modified(label, *args):
                data = original(label, *args)
                if label == name:
                    node = data
                    for k in keys[:-1]:
                        node = node[k]
                    node[keys[-1]] = value
                return data

            with self.subTest(name=name, keys=keys), patch.object(p, "read", modified):
                with self.assertRaisesRegex(ValueError, reason):
                    p.main()


if __name__ == "__main__":
    unittest.main()
