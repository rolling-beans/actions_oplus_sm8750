"""Offline regression checks for the R4.15 diagnostic lock."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dodge_gate as g
import dodge_susfs


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.spec = g.snapshot()
        self.rows = {k: dict(v, enabled=True, **self.spec["expected"][k])
                     for k, v in self.spec["dynamic"].items()}

    def test_inventory_and_deltas(self):
        ref = g.baseline()["dynamic"]
        changed = {k for k in ref if self.rows[k]["commit"] != ref[k]["commit"]}
        self.assertEqual(changed, {"autofdo", "nomount", "susfs", "bakasu"})
        self.assertEqual(self.rows["susfs"]["commit"], dodge_susfs.REVISION)
        self.assertEqual(self.rows["nomount"]["source_driver_version"], "24 (900)")
        self.assertEqual(self.rows["autofdo"]["sha256"], ref["autofdo"]["sha256"])
        self.assertEqual(self.spec["bakasu_driver"], 35354)
        self.assertEqual(ref["bakasu"]["actual_driver_version_code"], 35337)

    def test_full_snapshot_required(self):
        g.check_snapshot(self.spec, self.rows)
        for key in self.rows:
            with self.subTest(key=key):
                rows = copy.deepcopy(self.rows)
                rows.pop(key)
                with self.assertRaises(ValueError):
                    g.check_snapshot(self.spec, rows)
                for field in self.rows[key]:
                    rows = copy.deepcopy(self.rows)
                    rows[key][field] = None
                    with self.assertRaises(ValueError):
                        g.check_snapshot(self.spec, rows)

    def test_refuse_version_drift(self):
        for version in (None, 35337, "35354", True, 35355):
            self.rows["bakasu"]["actual_driver_version_code"] = version
            with self.assertRaisesRegex(ValueError, "actual_driver_version_code"):
                g.check_snapshot(self.spec, self.rows, linked=True)
        self.rows["bakasu"]["actual_driver_version_code"] = 35354
        g.check_snapshot(self.spec, self.rows, linked=True)

    def test_reject_modified_lock(self):
        with tempfile.TemporaryDirectory() as work:
            lock = Path(work) / "copy.json"
            lock.write_bytes(g.SNAPSHOT.read_bytes() + b" ")
            with patch.object(g, "SNAPSHOT", lock), self.assertRaisesRegex(ValueError, "snapshot"):
                g.snapshot()

    def test_exported_inputs_and_receipt(self):
        with tempfile.TemporaryDirectory() as work:
            w = Path(work)
            selection = g.load(g.BASE / "selection.json")
            out = w / "production-evidence"
            g.prod.dump(out / "selection.json", selection)
            ref = g.baseline()["fixed"]
            env = {name: ref[k]["commit"] for k, (name, _) in g.deps.FIXED_REPOS.items()}
            env.update(BUILD_INPUTS_JSON=json.dumps(selection["inputs"]), REVIEWED_DEFAULT="true",
                       GITHUB_ENV=str(w / "env"), CLANG_REV=ref["clang"]["revision"],
                       CLANG_GIT=ref["clang"]["prebuilts_commit"])
            with patch.dict(os.environ, env):
                g.pin(w)
                observed = g.deps.load_resolved(w, selection["inputs"])
                self.assertEqual(g.load(out / "dodge-refresh.json"), self.spec)
                exports = dict(l.split("=", 1) for l in (w / "env").read_text().splitlines())
                for k, (_, _, name, _) in g.deps.DYNAMIC.items():
                    self.assertEqual(exports[name], self.rows[k]["commit"])
                    self.assertEqual(observed[k], dict(self.spec["dynamic"][k], enabled=True))
                os.environ["CLANG_GIT"] = "0" * 40
                with self.assertRaisesRegex(ValueError, "Clang"):
                    g.pin(w)

    def test_reject_old_build(self):
        with self.assertRaises(ValueError):
            g.check_snapshot(self.spec, g.baseline()["dynamic"], linked=True)


if __name__ == "__main__":
    unittest.main()
