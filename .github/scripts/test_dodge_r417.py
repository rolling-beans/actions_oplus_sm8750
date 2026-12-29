"""R4.17 offline tests. The original R3.3 and R4.2 results remain negative for #355."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dodge_r42 as legacy
import dodge_r417 as r
from test_dodge_r42 import fixture


class Review(unittest.TestCase):
    def setUp(self):
        self.link = r.load(r.R35 / "linked-report.json")
        self.link["checks"]["bakasu_343"] = False
        self.review = r.load(r.R35 / "diagnostic-review.json")
        self.review["diagnostic_checks"]["same_strict_gate"] = False
        self.review["strict"] = legacy.diag.classify(self.link["checks"], {}, True)
        self.who = legacy.identity("a"*40, "123", "1")
        self.review.update(run="123", head=self.who["head"])

    def test_only_the_reviewed_difference(self):
        r.strict(self.link, self.review, self.who)
        with self.assertRaises(ValueError):
            legacy.strict(self.link, self.review, self.who)
        for key in self.link["checks"]:
            checks = dict(self.link["checks"])
            checks[key] = not checks[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.strict(dict(self.link, checks=checks), self.review, self.who)
        for key, value in (("invented", True), ("bakasu_343", 0)):
            with self.assertRaises(ValueError):
                checks = dict(self.link["checks"], **{key: value})
                r.strict(dict(self.link, checks=checks), self.review, self.who)
        with self.assertRaises(ValueError):
            r.strict(dict(self.link, checks={}), self.review, self.who)

    def test_no_missing_or_changed_probe(self):
        for k, v in self.review["diagnostic_checks"].items():
            changed = deepcopy(self.review)
            changed["diagnostic_checks"][k] = not v
            with self.subTest(key=k), self.assertRaises(ValueError):
                r.strict(self.link, changed, self.who)
        for name, value in (("boot_tested", True), ("release_allowed", True), ("errors", {"certs": "error"}),
                            ("runtime_provider", "builtin"), ("strict", {}), ("image_sha256", "9"*64)):
            with self.subTest(name=name), self.assertRaises(ValueError):
                r.strict(self.link, dict(self.review, **{name:value}), self.who)

    def test_dispatch_binding(self):
        for key, value in (("attempt", "2"), ("head", "b"*40), ("run", "456")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.strict(self.link, self.review, dict(self.who, **{key:value}))

    def test_no_extra_drift(self):
        idx = r.load(r.R35 / "ci.json")["artifact"]["entries"]
        old = {k:idx[k]["sha256"] for k in legacy.FIXED}
        hashes = r.reference()["extra_hashes"]
        r.fixed(hashes, old)
        for k in [*old, "production-evidence/prepared-manifest.json",
                  "production-evidence/prepared-files.jsonl.gz", "production-evidence/susfs-context.json"]:
            with self.subTest(name=k), self.assertRaises(ValueError):
                r.fixed(dict(hashes, **{k:"0"*64}), old)
        with self.assertRaises(ValueError):
            r.fixed(hashes, dict(old, **{"kout/.config":"0"*64}))

    def test_old_zram_preserved(self):
        old = r.load(r.R35 / "zram.json")["btf"]
        before = deepcopy(old)
        new = r.zram_reference(old)
        self.assertEqual(old, before)
        self.assertEqual(new["sha256"], r.reference()["btf"]["after"])
        for k, row in old["layouts"].items():
            self.assertEqual(new["layouts"][k], dict(row, id=row["id"]+8))
        old["layouts"]["zram"]["bytes"] += 8
        with self.assertRaises(ValueError):
            r.zram_reference(old)

    def test_changed_evidence(self):
        with patch.object(r, "REFERENCE", "0"*64), self.assertRaises(ValueError):
            r.reference()
        with patch.object(r, "BTF_REFERENCE", "0"*64), self.assertRaises(ValueError):
            r.zram_reference({})


class Binding(unittest.TestCase):
    def test_copy_and_verify(self):
        import lzma
        cfg = lzma.decompress((r.R35.parent / "350/kernel.config.xz").read_bytes())
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            who = legacy.identity("b"*40, "222", "1")
            image = fixture(root, cfg)
            out = root / "production-evidence"
            r.prod.dump(out / "linked-report.json", dict(image_sha256=r.digest(image.read_bytes()),
                                                        checks={k:False for k in r.reference()["link"]["strict_failed"]}))
            btf = root / "experiment-evidence/vmlinux.btf"
            btf.parent.mkdir()
            btf.write_bytes(image.read_bytes()[512:612])
            hashes = {"experiment-evidence/vmlinux.btf":r.digest(btf.read_bytes())}
            with patch.object(legacy, "profile", return_value=hashes):
                saved = legacy.capture(root, who, r417=True)
                self.assertEqual(saved["strict_failed"], r.reference()["link"]["strict_failed"])
                self.assertEqual(saved["profile"], "R4.17")
                self.assertFalse(any(saved[k] for k in ("release_allowed","boot_allowed","boot_tested","packaged")))
                self.assertEqual(saved, legacy.verify(root, root / "r42-review", who, r417=True))
                btf.write_bytes(b"absent fixture")
                hashes["experiment-evidence/vmlinux.btf"] = r.digest(btf.read_bytes())
                with self.assertRaisesRegex(ValueError, "linked BTF"):
                    legacy.verify(root, root / "r42-review", who, r417=True)


if __name__ == "__main__":
    unittest.main()
