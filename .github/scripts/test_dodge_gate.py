#!/usr/bin/env python3
"""Offline verification of actual controls, intentionally incompatible cases and guardrails."""
import contextlib
import gzip
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dodge_gate as g
import dodge_modules as modules
import dodge_manifest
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
                         "HZ HZ_250 HZ_300 CMDLINE ZRAM_DEF_COMP ZRAM_DEF_COMP_LZORLE".split()})
        stock = g.prod.config(g.DOC / "evidence/abi/stock.config")
        for key in set(mismatches) - {"CONFIG_CMDLINE"}:
            self.assertEqual(stock[key], g.REQUIRED[key])
        self.assertEqual(stock["CONFIG_ZRAM_WRITEBACK"], "y")
        self.assertEqual(stock["CONFIG_ZSMALLOC"], stock["CONFIG_ZRAM"])
        self.assertEqual(stock["CONFIG_ZRAM"], "m")
        self.assertEqual(stock["CONFIG_CMDLINE"], mismatches["CONFIG_CMDLINE"][1])
        self.assertEqual(g.REQUIRED["CONFIG_CMDLINE"],
                         stock["CONFIG_CMDLINE"][:-1] + ' module_blacklist=zram,zsmalloc"')

    def test_explicit_n_same_parser(self):
        for name in (".config", "embedded.config"):
            path = self.w / name
            text = "".join(f"# {s} is not set\n" if v == "n" else f"{s}={v}\n"
                           for s, v in g.REQUIRED.items())
            marker = "# CONFIG_ZRAM_WRITEBACK is not set"
            for value in (marker, "CONFIG_ZRAM_WRITEBACK=y", "", "CONFIG_ZRAM_WRITEBACK=m"):
                path.write_text(text.replace(marker, value))
                self.assertEqual(bool(g.required_mismatches(g.prod.config(path))), value != marker)
            path.write_text(text + "CONFIG_ZRAM_WRITEBACK=y\n")
            with self.assertRaises(ValueError):
                g.prod.config(path)

    def test_yy_critical_values(self):
        for name, value in {"CMDLINE": '"module_blacklist=zram"', "CMDLINE_EXTEND": "n",
                            "CMDLINE_FORCE": "y", "ZRAM": "m", "ZSMALLOC": "m",
                            "ZRAM_MULTI_COMP": "n", "SWAP": "n"}.items():
            key = "CONFIG_" + name
            for alt in (None, value):
                actual = dict(g.REQUIRED)
                if alt is None:
                    actual.pop(key)
                else:
                    actual[key] = alt
                self.assertEqual(set(g.required_mismatches(actual)), {key})

    def test_static_review_is_not_runtime(self):
        r = g.rom.read_tables()["13.2"]
        table = g.old_exports()
        p = self.w / "kout/modules.builtin"
        paths = ["kernel/mm/zsmalloc.ko", "kernel/drivers/block/zram/zram.ko"]
        for lines in (None, paths[:1], paths + paths[:1], paths):
            if lines is not None:
                p.write_text("\n".join(lines))
            result = g.zram_review(p.parent, table, r)
            self.assertEqual(result["builtin_paths_ok"], lines == paths)
            self.assertTrue(result["zs_gpl_crc_ok"] and result["early_swap_export_ok"])
            self.assertTrue(result["raw_expected_only"])
            self.assertEqual(len(result["raw_overlap"]), 11)
            self.assertEqual(result["if_both_denied"]["n"], 591)
            self.assertFalse(result["if_both_denied"]["overlap"])
            self.assertEqual(len(result["if_both_denied"]["missing"]), 5)
            self.assertIsNone(result["runtime_provider"])
            self.assertIsNone(result["runtime_writeback"])
            self.assertFalse(result["release_allowed"])

    def test_wrong_zs_crc_and_swap_namespace(self):
        table = g.old_exports()
        table["zs_malloc"][0] = "0x00000000"
        table["si_swapinfo"].pop()
        result = g.zram_review(self.w / "kout", table, g.rom.read_tables()["13.2"])
        self.assertFalse(result["raw_expected_only"] or result["zs_gpl_crc_ok"] or result["early_swap_export_ok"])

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
        self.assertEqual(len(manifest), 32)
        self.assertEqual(list(dict.fromkeys(r["phase"] for r in manifest)), list(series.PHASES))
        self.assertEqual(sum(r["phase"] == "opt" for r in manifest), 22)
        self.assertEqual(len({r["path"] for r in manifest}), 32)
        with self.assertRaises(ValueError):
            series.prepare(manifest[1], b"changed")
        with self.assertRaises(ValueError):
            series.apply(self.w, "verify")
        with self.assertRaises(ValueError):
            series.apply(self.w, "bbr3")
        self.assertFalse(any("optional" in r["path"] for r in manifest))

    def test_excluded_pm_patches_are_rejected_even_at_expected_count(self):
        manifest = g.load(series.MANIFEST)
        row = next(r for r in manifest if r["phase"] == "opt")
        for name in ("add_timeout_wakelocks_globally.patch", "minimise_wakeup_time.patch"):
            path = "wildkernels_patches/common/" + name
            self.assertNotIn(path, [r["path"] for r in manifest])
            with self.subTest(name=name), patch.object(series, "MANIFEST", self.w / "series.json"):
                modified = [dict(r, path=path) if r is row else r for r in manifest]
                series.MANIFEST.write_text(json.dumps(modified))
                with self.assertRaisesRegex(ValueError, "Excluded PM patch"):
                    series.apply(self.w, "polly")

    def test_only_two_pm_patches_removed_from_351(self):
        evidence = g.DOC / "evidence/r3"
        previous = (evidence / "r35/series-351.json").read_bytes()
        for folder in ("350", "r33"):
            ci = g.load(evidence / folder / "ci.json")
            retained = ci["artifact"]["entries"]["production-evidence/series.json"]
            self.assertEqual(hashlib.sha256(previous).hexdigest(), retained["sha256"])
        expected = [r for r in json.loads(previous) if Path(r["path"]).name not in series.EXCLUDED_PM]
        self.assertEqual(g.load(series.MANIFEST), expected)

    def test_pm_sources_match_crdroid_37(self):
        reviewed = g.load(g.DOC / "evidence/r3/r34/pm.json")["sources_37_351"]
        paths = ("kernel/power/wakelock.c", "kernel/time/alarmtimer.c")
        self.assertEqual(series.STOCK_PM, {p: reviewed[p][0] for p in paths})
        for path in paths:
            self.assertNotEqual(reviewed[path][0], reviewed[path][1])

    def test_pm_guard_rejects_modified_and_missing_sources(self):
        samples = {
            "kernel/power/wakelock.c": (b"__pm_stay_awake(wl->ws);", b"__pm_wakeup_event(wl->ws, 500);"),
            "kernel/time/alarmtimer.c": (b"pm_wakeup_event(dev, 2 * MSEC_PER_SEC);",
                                         b"pm_wakeup_event(dev, ktime_to_ms(min) + 1);"),
        }
        for path, (good, _) in samples.items():
            (self.w / path).parent.mkdir(parents=True)
            (self.w / path).write_bytes(good)
        with patch.object(series, "STOCK_PM", {p: series.digest(v[0]) for p, v in samples.items()}):
            series.validate_pm(self.w)
            for path, (good, reverted) in samples.items():
                with self.subTest(path=path):
                    target = self.w / path
                    target.write_bytes(reverted)
                    with self.assertRaisesRegex(ValueError, "Unexpected PM source: " + path):
                        series.validate_source(self.w)
                    target.unlink()
                    with self.assertRaisesRegex(ValueError, "Missing regular PM source: " + path):
                        series.validate_pm(self.w)
                    target.write_bytes(good)

    def test_layout_diagnostics_retain_removed_types(self):
        delta = g.layout_delta({"task_struct": [["changed"]]})
        self.assertEqual(len(delta["delta"]), 35)

    def test_module_graph_and_namespaces(self):
        release = g.rom.read_tables()["13.2"]
        table = g.old_exports()
        kernel = {m: int(r[0], 16) for m, r in table.items()}
        magic = "SMP preempt mod_unload modversions aarch64"
        for early, counts in ((False, (439, 489, 994, 5718, 122)), (True, (123, 125, 610, 3269, 35))):
            info = modules.inventory(release, early, kernel, table, magic)
            self.assertEqual(tuple(info[k] for k in ("requests", "closure", "direct_dependencies",
                                                     "expanded_dependencies", "namespaced_vmlinux_imports")), counts)
            self.assertFalse(info["missing_namespaces"])
            self.assertEqual(len(info["kernel_module_export_collisions"]), 0 if early else 11)
        with self.assertRaises(ValueError):
            modules.inventory(release, True, kernel, table, "different")
        table["module_layout"] = table["module_layout"][:3] + ["MISSING_TEST_NS"]
        bad = modules.inventory(release, True, kernel, table, magic)
        self.assertEqual(len(bad["missing_namespaces"]), 399)

    def test_policy_is_conditional_on_key_and_allowlist(self):
        meta = modules.rows("dlkm")
        release = g.rom.read_tables()["13.2"]
        kernel = release["vmlinux_exports"]
        a = modules.policy(release, meta, kernel, set(), {"zs_malloc"})
        self.assertFalse(any(any(case.values()) for case in a.values()))
        b = modules.policy(release, meta, kernel, {"module_layout"}, {"zs_malloc"})
        self.assertIn(["zsmalloc.ko", "zs_malloc"], b["no_rom_key"]["restricted_exports"])
        self.assertNotIn(["zsmalloc.ko", "zs_malloc"], b["system_trusted"]["restricted_exports"])

    def test_generated_tables_and_vermagic(self):
        p = self.w / "include/generated"
        p.mkdir(parents=True)
        header = p / "gki_module_unprotected.h"
        header.write_text('static const char gki_unprotected_symbols[][MAX] = {\n "symbol",\n};\n')
        self.assertEqual(modules.symbols(self.w, "unprotected"), {"symbol"})
        marker = self.w / "marker"
        marker.write_bytes(b"fixture\0test SMP modversions aarch64\0")
        self.assertEqual(modules.vermagic(marker, "test"), "SMP modversions aarch64")
        with self.assertRaises(ValueError):
            modules.vermagic(marker, "wrong")

    def test_manifest_and_tree_delta(self):
        stored = g.DOC / "evidence/r2/palazik-to-r2-before-patches.tsv.xz"
        changed = lzma.decompress(stored.read_bytes())
        self.assertEqual(hashlib.sha256(changed).hexdigest(), g.dodge_merge.PATH_DELTA)
        self.assertEqual(len(changed.splitlines()), 6960)
        root = self.w / "sample"
        root.mkdir()
        (root / ".git").mkdir()
        (root / ".git/ignored").write_text("metadata")
        (root / "link").symlink_to("source.S")
        (root / "source.S").write_text("fixture")
        (root / "Kbuild").touch(mode=0o755)
        path = self.out / "test.gz"
        first = dodge_manifest.capture(root, path)
        data = gzip.decompress(path.read_bytes())
        self.assertEqual(first["entries"], 3)
        self.assertEqual(hashlib.sha256(data).hexdigest(), first["sha256_uncompressed"])
        self.assertEqual({json.loads(x)[0] for x in data.splitlines()}, {"120000", "100755", "100644"})
        self.assertEqual(first, dodge_manifest.capture(root, path))
        (root / "source.S").write_text("changed")
        self.assertNotEqual(first, dodge_manifest.capture(root, path))

if __name__ == "__main__":
    unittest.main()
