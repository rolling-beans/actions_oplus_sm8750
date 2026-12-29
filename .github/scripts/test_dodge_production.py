#!/usr/bin/env python3
"""Offline tests. Installer fixtures are ordinary files under a temporary directory."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch

import dodge_ak3 as ak
import dodge_production as gate


class Production(unittest.TestCase):
    def test_selection(self):
        c = gate.prod.read_contract()
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            for args, accept in [({}, True), ({"github_release": True, "ksumi_lkm": True}, True),
                                 ({"lto_type": "full"}, False), ({"SUSFS": False}, False)]:
                with patch.dict(os.environ, GITHUB_ENV=str(w / "env"),
                                BUILD_INPUTS_JSON=json.dumps(c["default_inputs"] | args)):
                    if accept:
                        gate.select(w)
                        self.assertEqual(gate.load(w / "production-evidence/selection.json")["profile"], gate.PROFILE)
                    else:
                        with self.assertRaises(ValueError):
                            gate.select(w)

    def test_profile(self):
        ref = gate.reference()
        self.assertEqual(ref["build"], 356)
        self.assertEqual(ref["export_count"], 17555)
        self.assertEqual(ref["series_sha256"], gate.prod.digest(gate.dodge_series.MANIFEST))
        manifest = gate.load(gate.dodge_series.MANIFEST)
        self.assertEqual(len(manifest), 33)
        self.assertEqual(manifest[-1]["phase"], "icc")
        row = manifest[-1]
        path = gate.dodge_series.ROOT / row["path"].removeprefix("ci-tools/")
        raw = gate.dodge_series.prepare(row, path.read_bytes())
        self.assertEqual(raw.count(b'+\tdebugfs_create_str('), 2)
        self.assertEqual(raw.count(b', 0400,'), 2)
        with self.assertRaises(ValueError):
            gate.dodge_series.prepare(row, raw + b"\n")

    def test_recovery_profile(self):
        old, new = gate.reference(), gate.build_reference()
        self.assertEqual(set(old), set(new))
        self.assertEqual({k for k in old if old[k] != new[k]},
                         {"config_raw_sha256", "config_canonical_sha256"})
        self.assertEqual(gate.REQUIRED["CONFIG_BBG"], "y")
        self.assertEqual(gate.REQUIRED["CONFIG_BBG_BLOCK_BOOT"], "n")
        self.assertEqual(gate.REQUIRED["CONFIG_BBG_BLOCK_RECOVERY"], "n")

    def test_constraints_even_with_matching_digests(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config"
            for mutation in ({}, {"CONFIG_ZRAM_WRITEBACK": "y"}, {"CONFIG_ZSMALLOC": "m"},
                             {"CONFIG_BBG": "n"}, {"CONFIG_BBG_BLOCK_RECOVERY": "y"},
                             {"CONFIG_BBG_BLOCK_BOOT": "y"}, {"CONFIG_BBG_BLOCK_RECOVERY": None},
                             {"CONFIG_HZ": "1000"}, {"CONFIG_CMDLINE": '""'}):
                cfg.write_text("".join(f"# {k} is not set\n" if v == "n" else f"{k}={v}\n"
                                       for k, v in (gate.REQUIRED | mutation).items() if v is not None))
                ref = {"config_raw_sha256": gate.prod.digest(cfg),
                       "config_canonical_sha256": gate.prod.canonical(gate.prod.config(cfg))}
                self.assertEqual(gate.exact_config(cfg, ref), not mutation)

    def test_overlap(self):
        zs = gate.dm.rom.read_tables()["13.2"]["exports"]["zsmalloc.ko"]
        clear = {k: [] for k in ("missing", "wrong", "direct", "indirect", "overlap")}
        raw = dict(clear, n=593, overlap=[(s, "zsmalloc.ko", True) for s in zs])
        early = dict(clear, n=399)
        zram = dict(if_both_denied=dict(clear, n=591), builtin_paths_ok=True, zs_gpl_crc_ok=True,
                    early_swap_export_ok=True, raw_expected_only=True)
        dlkm = dict(kernel_module_export_collisions=[["zsmalloc.ko", s, v, v] for s, v in zs.items()],
                    closure_direct_failed=[], closure_indirect_failed=[], missing_namespaces=[])
        review = dict(dlkm=dlkm, vendor_boot=dict(dlkm, kernel_module_export_collisions=[]),
                      conditional_gki_denials={k: {"restricted_imports": [], "restricted_exports": []}
                                              for k in ("system_trusted", "no_rom_key")})
        req = {n: {"static_clear_both_hypotheses": True} for n in ("6lowpan.ko", "msm_sysstats.ko")}
        symbols = {k: [v, "vmlinux", "EXPORT_SYMBOL_GPL"] for k, v in gate.NEW_EXPORTS.items()}

        def check():
            return gate.module_checks(raw, early, zram, review, req, symbols)

        self.assertTrue(all(check().values()))
        del review["conditional_gki_denials"]["no_rom_key"]
        self.assertFalse(check()["module_policy"])
        raw["overlap"].append(("unexpected", "extra.ko", True))
        self.assertFalse(check()["raw_593"])
        dlkm["kernel_module_export_collisions"][0][-1] ^= 1
        self.assertFalse(check()["only_expected_11"])
        zram["if_both_denied"]["wrong"] = ["bad CRC"]
        self.assertFalse(check()["effective_591"])
        del symbols["xhci_portsc_readl"]
        self.assertFalse(check()["tty_xhci"])

    def test_refuse_unreviewed_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / "Image").write_bytes(b"fixture")
            for status, sha, ok in [("FAIL", ak.digest(w / "Image"), True),
                                    ("PASS_DODGE_164_356", "0" * 64, True),
                                    ("PASS_DODGE_164_356", ak.digest(w / "Image"), False)]:
                (w / "linked-report.json").write_text(json.dumps(
                    dict(status=status, image_sha256=sha, checks={"config": ok})))
                with self.assertRaisesRegex(ValueError, "unapproved"):
                    ak.stage(w, w)


PROPS = r"""
getprop() {
  case "$1" in
    ro.boot.slot_suffix) echo "$CURRENT" ;;
    ro.crdroid.device) echo dodge ;;
    ro.crdroid.display.version) echo v13.2-20261222 ;;
    ro.build.version.incremental) echo 37 ;;
  esac
}
sync() { :; }
"""
STUB = r"""
abort() { echo "$*"; exit 1; }
ui_print() { echo "$*"; }
SLOT=$CURRENT
if [ "$SLOT_SELECT" = inactive ]; then
  case "$CURRENT" in _a) SLOT=_b ;; _b) SLOT=_a ;; esac
fi
BLOCK=$BLOCK$SLOT
BOOTIMG=boot.img
SPLITIMG=split_img
split_boot() { cp "$BLOCK" "$BOOTIMG"; }
flash_boot() {
  echo "$SLOT" >> writes
  cp "$BOOTIMG" boot-new.img
  printf update | dd of=boot-new.img bs=1 seek=4096 conv=notrunc 2>/dev/null
  if [ "$FAULT" != write ]; then cp boot-new.img "$BLOCK"; fi
}
"""


class Installer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = w = Path(temp.name)
        for directory in ("dev/block/by-name", "tools", "split_img", "metadata/ota/snapshots", "system/bin"):
            (w / directory).mkdir(parents=True)
        (w / "tools/ak3-core.sh").write_text(STUB)
        (w / "metadata/ota/state").touch()
        (w / "split_img/kernel").write_bytes(b"original")
        (w / "Image").write_bytes(b"fixture")
        (w / "Image.sha256").write_text(ak.digest(w / "Image") + "  Image\n")
        service = w / "system/bin/service"
        service.write_text("""#!/bin/sh
[ "$1 $2 $3 $4" = 'call android.hardware.boot.IBootControl/default 6 i32' ] || exit 1
echo "$5" >> slot-query
[ "$FAULT" != unbootable ] && echo 'Result: Parcel( 00000000 00000001 .......)'
""")
        service.chmod(0o755)
        text = ak.OVERLAY.read_text()
        for path in ("/dev/block", "/sys/class", "/system/bin", "/metadata/ota", "/postinstall"):
            text = text.replace(path, str(w) + path)
        text = text.replace(" -b ", " -f ").replace("100663296", "8192")
        image = bytearray(8192)
        image[:8] = b"ANDROID!"
        image[40] = 4
        for part, size, sha in re.findall(r'partition (\w+) (\d+)(?: ([a-f0-9]{64}))?', text):
            data = part.encode() if sha else bytes(image)
            if sha:
                text = text.replace(sha, hashlib.sha256(data).hexdigest())
            for slot in ("_a", "_b"):
                name = part + slot
                self.node(name).write_bytes(data)
                meta = w / "sys/class/block" / name
                meta.mkdir(parents=True, exist_ok=True)
                (meta / "uevent").write_text("PARTNAME=" + name + "\n")
                (meta / "size").write_text(str(int(size) // 512) + "\n")
        (w / "anykernel.sh").write_text(PROPS + text)

    def node(self, name):
        return self.w / "dev/block/by-name" / name

    def execute(self, requested="", current="_b", fault="", reject=False):
        env = dict(os.environ, DODGE_REQUESTED_SLOT=requested, CURRENT=current, FAULT=fault)
        result = sp.run([os.environ.get("TEST_SHELL", "bash"), "anykernel.sh"],
                        cwd=self.w, env=env, text=True, stdout=sp.PIPE, stderr=sp.STDOUT)
        self.assertEqual(result.returncode == 0, not reject, result.stdout)
        if reject and fault != "write":
            self.assertFalse((self.w / "writes").exists(), result.stdout)
        return result.stdout

    def test_repeat_and_switch(self):
        self.execute("a")
        self.execute("_a", current="_a")
        self.execute()
        self.execute("b", current="_a")
        self.assertEqual((self.w / "writes").read_text().split(), ["_a", "_a", "_b", "_b"])
        self.assertEqual((self.w / "slot-query").read_text().split(), list("00001111"))
        for slot in ("a", "b"):
            self.assertEqual(self.node("init_boot_" + slot).read_bytes(), b"init_boot")

    def test_bad_selection(self):
        self.execute("other", reject=True)
        self.execute(current="_x", reject=True)
        self.execute(fault="unbootable", reject=True)

    def test_incompatible_slot(self):
        for part in ("init_boot", "vendor_boot", "dtbo", "vbmeta", "boot"):
            node = self.node(part + "_a")
            original = node.read_bytes()
            node.write_bytes(b"changed")
            self.execute("a", reject=True)
            node.write_bytes(original)

    def test_ota_or_bad_image(self):
        state = self.w / "metadata/ota/state"
        state.write_bytes(b"in progress")
        self.execute(reject=True)
        state.write_bytes(b"")
        (self.w / "Image").write_bytes(b"modified")
        self.execute(reject=True)

    def test_readback(self):
        self.assertIn("Boot readback failed", self.execute(fault="write", reject=True))


if __name__ == "__main__":
    unittest.main()
