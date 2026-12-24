#!/usr/bin/env python3
"""Offline verification of actual controls, intentionally incompatible cases and guardrails."""
import contextlib
import io
import json
import lzma
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dodge_gate as g
import dodge_series as series


class DodgeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = Path(tmp.name)
        self.out = self.w / "production-evidence"
        self.out.mkdir()
        (self.w / "kout").mkdir()

    def test_select_and_pin(self):
        profile = g.load(g.BASE / "selection.json")
        self.assertEqual(profile, g.prod.select_inputs(g.prod.read_contract(), profile["inputs"]))
        ref = g.baseline()["fixed"]
        env = {name: ref[k]["commit"] for k, (name, _) in g.deps.FIXED_REPOS.items()}
        env.update(BUILD_INPUTS_JSON=json.dumps(profile["inputs"]), REVIEWED_DEFAULT="true",
                   GITHUB_ENV=str(self.w / "env"), CLANG_REV=ref["clang"]["revision"],
                   CLANG_GIT=ref["clang"]["prebuilts_commit"])
        g.prod.dump(self.out / "selection.json", profile)
        with patch.dict(os.environ, env):
            g.pin(self.w)
            selected = g.deps.load_resolved(self.w, profile["inputs"])
            self.assertEqual(len(selected), 6)
            self.assertEqual(os.environ["DODGE_AFDO_SHA256"], g.baseline()["dynamic"]["autofdo"]["sha256"])
            for name in ("ksumi_lkm", "github_release", "lz4kd_enable", "bore_enable"):
                modified = profile["inputs"].copy()
                modified[name] = not modified[name]
                os.environ["BUILD_INPUTS_JSON"] = json.dumps(modified)
                g.prod.dump(self.out / "selection.json", g.prod.select_inputs(g.prod.read_contract(), modified))
                with self.assertRaises(ValueError):
                    g.pin(self.w)

    def test_historical_config_is_rejected(self):
        mismatches = g.config_delta(g.BASE / "kernel.config")["required_mismatches"]
        self.assertEqual(set(mismatches), {"CONFIG_" + n for n in
                         "HZ HZ_250 HZ_300 ZRAM ZSMALLOC ZRAM_DEF_COMP ZRAM_DEF_COMP_LZORLE ZRAM_WRITEBACK".split()})
        stock = g.prod.config(g.DOC / "evidence/abi/stock.config")
        for key in mismatches:
            self.assertEqual(stock[key], g.REQUIRED[key])

    def test_both_cli_targets_and_early(self):
        p = self.w / "kout/vmlinux.symvers"
        p.write_bytes(lzma.decompress((g.BASE / "vmlinux.symvers.xz").read_bytes()))
        with contextlib.redirect_stdout(io.StringIO()):
            details = g.rom_reports(self.w)
        self.assertEqual(details["rom_codes"], {"13.2": 1, "13.1": 2})
        self.assertFalse(details["gpl_crc_ok"])
        self.assertEqual(g.load(self.out / "exports-delta.json"), {})
        result = g.load(self.out / "kmi-13.2.json")["cases"]
        self.assertEqual(len(result["dlkm"]["missing"]), 5)
        self.assertEqual(result["dlkm"]["indirect"], ["ftdi_sio.ko"])
        self.assertEqual(result["vendor_boot"]["n"], 399)
        self.assertFalse(result["vendor_boot"]["direct"])
        with p.open("a") as out:
            out.write("0x01234567\tforeign\tmodule\tEXPORT_SYMBOL\n")
        with self.assertRaises(ValueError):
            g.rom_reports(self.w)

    def test_zsmalloc_provider_model(self):
        kernel = {k: int(v[0], 16) for k, v in g.old_exports().items()}
        tables = g.rom.read_tables()
        for tag in ("13.1", "13.2"):
            release = tables[tag]
            exports = release["exports"]["zsmalloc.ko"]
            self.assertEqual(len(exports), 11)
            self.assertTrue(all(kernel[k] == v == release["imports"]["zram.ko"][k]
                                for k, v in exports.items()))
            model = {k: v for k, v in kernel.items() if k not in exports}
            for early in ([False, True] if tag == "13.2" else [False]):
                old = g.rom.check(release, kernel, early)
                new = g.rom.check(release, model, early)
                self.assertEqual(len(old["overlap"]), 0 if early else 11)
                self.assertFalse(new["overlap"] or new["wrong"])
                self.assertEqual(old["missing"], new["missing"])
                self.assertEqual(old["indirect"], new["indirect"])
        legacy = g.rom.check(tables["13.1"], tables["13.2"]["vmlinux_exports"])
        self.assertEqual({e[1] for e in legacy["missing"]}, {"__tty_port_tty_hangup"})

    def test_bad_series(self):
        manifest = g.load(series.MANIFEST)
        self.assertEqual(len(manifest), 34)
        self.assertEqual(list(dict.fromkeys(r["phase"] for r in manifest)), list(series.PHASES))
        self.assertEqual(sum(r["phase"] == "opt" for r in manifest), 24)
        with self.assertRaises(ValueError):
            series.prepare(manifest[1], b"changed")
        with self.assertRaises(ValueError):
            series.apply(self.w, "verify")
        with self.assertRaises(ValueError):
            series.apply(self.w, "bbr3")
        self.assertFalse(any("optional" in r["path"] for r in manifest))

    def test_layout_diagnostics_retain_removed_types(self):
        delta = g.layout_delta({"task_struct": [["changed"]]})
        self.assertEqual(len(delta["delta"]), 35)


if __name__ == "__main__":
    unittest.main()
