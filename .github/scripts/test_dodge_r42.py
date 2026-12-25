#!/usr/bin/env python3
"""R4.2 controls. All Image-like fixtures are inert bytes in temporary directories."""
import gzip
import json
import lzma
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import dodge_boot as b
import dodge_r42 as r

HEAD = "a" * 40


def event():
    return dict(GITHUB_REPOSITORY=r.REPO, GITHUB_REF="refs/heads/" + r.BRANCH,
                GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_RUN_ID="11", GITHUB_RUN_ATTEMPT="1",
                GITHUB_WORKFLOW_REF=f"{r.REPO}/{r.WORKFLOW}@refs/heads/{r.BRANCH}",
                DODGE_REVIEW_OUTPUT="review-image", GITHUB_SHA=HEAD)


def fixture(root, cfg, cmdline=None):
    """Provide the pieces needed by inspect() after the separate profile check."""
    raw = bytearray(2 << 20)
    raw[:2], raw[56:60] = b"MZ", b"ARM\x64"
    struct.pack_into("<QQQ", raw, 8, 0, len(raw) + 4096, 10)
    der = subprocess.run(["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-x509",
                          "-keyout", "/dev/null", "-outform", "DER", "-subj", "/CN=fixture"],
                         check=True, capture_output=True).stdout
    block = der + bytes(-len(der) % 8)
    release = "6.6.164-palaziks-ShiftPorts"
    suffix = "SMP preempt mod_unload modversions aarch64"
    line = cmdline or json.loads(r.gate.REQUIRED["CONFIG_CMDLINE"])
    for pos, part in ((512, block), (2048, line.encode() + b"\0"),
                      (4096, f"{release} {suffix}\0".encode()),
                      (8192, b"IKCFG_ST" + gzip.compress(cfg) + b"IKCFG_ED")):
        raw[pos:pos + len(part)] = part
    image = root / r.prod.IMAGE
    image.parent.mkdir(parents=True, exist_ok=True)
    image.write_bytes(raw)
    for name in ("kout/.config", "production-evidence/embedded.config", "resolved-kernel.config"):
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(cfg)
    out = root / "production-evidence"
    saved = root / "kout/include/config/kernel.release"
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(release + "\n")
    trust = r.load(r.R35 / "trust-review.json")
    trust.update(r.diag.certs(block, len(block), der, b""))
    trust.update(image_list_offset=512, list_size=len(block), module_region_size=len(block),
                 list_sha256=b.digest(block), image_sha256=b.digest(raw))
    r.prod.dump(out / "trust-review.json", trust)
    r.prod.dump(out / "linked-report.json", dict(image_sha256=b.digest(raw)))
    r.prod.dump(out / "module-review.json", dict(vermagic_suffix=suffix))
    return image


class Dispatch(unittest.TestCase):
    def test_scope_and_identity(self):
        self.assertEqual(r.check_env(event()), r.identity(HEAD, "11", "1"))
        for k, v in dict(GITHUB_REF="refs/heads/master", GITHUB_REPOSITORY="different/repo",
                         GITHUB_WORKFLOW_REF="other", GITHUB_EVENT_NAME="push",
                         DODGE_REVIEW_OUTPUT="diagnostics", GITHUB_RUN_ID="",
                         GITHUB_RUN_ATTEMPT="0", GITHUB_SHA="a" * 39).items():
            with self.subTest(field=k), self.assertRaises(ValueError):
                r.check_env(dict(event(), **{k: v}))

    def test_reference_gate(self):
        link, review = [r.load(r.R35 / name) for name in ("linked-report.json", "diagnostic-review.json")]
        who = r.identity(review["head"], review["run"], "1")
        r.strict(link, review, who)
        for key in link["checks"]:
            with self.subTest(check=key), self.assertRaises(ValueError):
                r.strict(dict(link, checks=dict(link["checks"], **{key: not link["checks"][key]})),
                         review, who)
        for key, value in (("run", "1"), ("head", HEAD), ("release_allowed", True),
                           ("errors", {"strict": "failed"}), ("runtime_provider", "builtin")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.strict(link, dict(review, **{key: value}), who)

    def test_no_capture_on_profile_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(FileNotFoundError):
                r.capture(root, r.check_env(event()))
            self.assertFalse((root / "r42-review").exists())


class ImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = lzma.decompress((r.R35.parent / "350/kernel.config.xz").read_bytes())
        cls.who = r.check_env(event())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "r42-review"
        # Test Image extraction and binding separately from replaying real diagnostics.
        mocked = patch.object(r, "profile", return_value={"fixture": "test"})
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_capture_verify_and_no_overwrite(self):
        fixture(self.root, self.cfg)
        report = r.capture(self.root, self.who)
        self.assertEqual(r.verify(self.root, self.folder, self.who), report)
        self.assertFalse(report["release_allowed"] or report["boot_allowed"])
        self.assertIsNone(report["runtime_writeback"])
        with self.assertRaises(FileExistsError):
            r.capture(self.root, self.who)
        with self.assertRaisesRegex(ValueError, "binding"):
            r.verify(self.root, self.folder, dict(self.who, attempt="2"))
        (self.folder / "review.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "binding"):
            r.verify(self.root, self.folder, self.who)

    def test_extra_or_changed_image(self):
        fixture(self.root, self.cfg)
        r.capture(self.root, self.who)
        path = self.folder / "Image"
        with path.open("ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "identity"):
            r.verify(self.root, self.folder, self.who)
        (self.folder / "other").touch()
        with self.assertRaisesRegex(ValueError, "unexpected"):
            r.verify(self.root, self.folder, self.who)

    def test_explicit_disabled_writeback_only(self):
        off = b"# CONFIG_ZRAM_WRITEBACK is not set"
        self.assertEqual(self.cfg.count(off), 1)
        for s in (b"CONFIG_ZRAM_WRITEBACK=y", b"", b"CONFIG_ZRAM_WRITEBACK=n", off+b"\n"+off):
            with self.subTest(value=s), self.assertRaises(ValueError):
                r.zram_link.require_config(self.cfg.replace(off, s).decode())

    def test_bad_embedded_config(self):
        fixture(self.root, self.cfg)
        (self.root / "kout/.config").write_bytes(self.cfg + b"\n")
        with self.assertRaisesRegex(ValueError, "IKCONFIG"):
            r.capture(self.root, self.who)

    def test_missing_compiled_argument(self):
        fixture(self.root, self.cfg, "console=ttynull")
        with self.assertRaisesRegex(ValueError, "compiled command"):
            r.capture(self.root, self.who)

    def test_bad_cert(self):
        path = fixture(self.root, self.cfg)
        trust = r.load(self.root / "production-evidence/trust-review.json")
        raw = bytearray(path.read_bytes())
        raw[516] ^= 1
        with self.assertRaisesRegex(ValueError, "certificate list"):
            r.certificate(raw, trust)
        with self.assertRaisesRegex(ValueError, "trust claim"):
            r.certificate(path.read_bytes(), dict(trust, rom_key_trusted=True))


class Packaging(unittest.TestCase):
    def test_limits(self):
        max_size = b.BOOT_SIZE - b.MAX_METADATA - b.PAGE
        self.assertEqual(b.plan(max_size)["remaining_bytes"], 0)
        self.assertEqual(b.plan(b.BOOT_KERNEL)["avb_original_bytes"], 36614144)
        for n in (max_size + 1, 0, -1):
            with self.assertRaisesRegex(ValueError, "capacity"):
                b.plan(n)

    def test_exact_v4_template(self):
        raw = bytearray(22 * b.PAGE)
        raw[:8] = b"ANDROID!"
        body = b"inert"
        struct.pack_into("<9I", raw, 8, len(body), 0, 570425772, 1584, 0, 0, 0, 0, 4)
        raw[b.PAGE:b.PAGE+len(body)] = body
        with patch.object(b, "BOOT_SIZE", len(raw)):
            self.assertEqual(b.payload(raw, body)["kernel_bytes"], len(body))
            for p in (0, 8, 12, 16, 20, 24, 40, 44, 1580, 3000, b.PAGE, b.PAGE + len(body)):
                with self.subTest(offset=p), self.assertRaises(ValueError):
                    other = raw.copy()
                    other[p] ^= 1
                    b.payload(other, body)

    def test_envelope(self):
        raw = bytearray(5 * b.PAGE)
        end = 2 * b.PAGE
        struct.pack_into(">4sIIQQQ", raw, len(raw)-64, b"AVBf", 1, 0, end, end, 2368)
        self.assertEqual(len(b.envelope(raw, end)), 2368)
        for pos in (-64, -57, -45, -37, -29, -5, end+2370):
            with self.subTest(offset=pos), self.assertRaises(ValueError):
                bad = raw.copy()
                bad[pos] ^= 1
                b.envelope(bad, end)

    def test_reject_special_and_symlink(self):
        with tempfile.TemporaryDirectory() as root:
            link = Path(root) / "link"
            link.symlink_to(__file__)
            for p in (link, Path(root)):
                with self.assertRaisesRegex(ValueError, "regular file"):
                    b.regular(p, p.lstat().st_size)


if __name__ == "__main__":
    unittest.main()
