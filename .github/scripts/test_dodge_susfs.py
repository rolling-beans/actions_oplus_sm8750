#!/usr/bin/env python3
"""Read-only checks on the actual pinned input before touching the source tree."""
import difflib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import dodge_susfs as ctx

DOC = Path(__file__).resolve().parents[2] / "docs/research/dodge-6.6.164"
REVIEW = json.loads((DOC / "evidence/r3/349/offline.json").read_text())["isolated_context_replay"]
INPUT = None


class ContextTests(unittest.TestCase):
    def test_pins(self):
        ref = json.loads(Path(__file__).with_name("dodge-refresh.json").read_text())
        current = json.loads((DOC / "evidence/r4/r415/patch.json").read_text())
        self.assertEqual(ctx.REVISION, ref["dynamic"]["susfs"]["commit"])
        self.assertEqual(ctx.SOURCE, current["source_sha256"])
        self.assertEqual(ctx.ADAPTED, current["adapted_sha256"])
        self.assertEqual(ctx.LOGS, current["log_sha256"])
        self.assertEqual(ctx.BEFORE, current["before"])
        self.assertEqual(ctx.AFTER, current["after"])
        for path, digest in REVIEW["context_only"]["post_vfs_sha256"].items():
            self.assertEqual(ctx.AFTER[path], digest)

    def test_different_revision(self):
        with self.assertRaisesRegex(ValueError, "revision"):
            ctx.apply(None, None, None, "0" * 40)

    def test_vfs_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "fs").mkdir()
            (root / "fs/stat.c").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "fs/stat.c"):
                ctx.verify_vfs(root, {"fs/stat.c": ctx.AFTER["fs/stat.c"]})


class PinnedPatchTests(unittest.TestCase):
    def setUp(self):
        if INPUT is None:
            self.skipTest("Pass the unmodified external patch as an absolute path")
        self.raw = INPUT.read_bytes()

    def test_exact_review_delta(self):
        output = ctx.adapt(self.raw)
        diff = difflib.diff_bytes(difflib.unified_diff, self.raw.splitlines(True),
                                  output.splitlines(True), b"source.patch", b"review.patch", n=0)
        self.assertEqual(b"".join(diff), REVIEW["proposal_only_vfs_context_delta"].encode())
        self.assertEqual(ctx.payload(self.raw), ctx.payload(output))
        self.assertEqual(INPUT.read_bytes(), self.raw)

    def test_changed_input(self):
        with self.assertRaisesRegex(ValueError, "input"):
            ctx.adapt(self.raw + b"\n")

    def test_double_adaptation(self):
        with self.assertRaisesRegex(ValueError, "input"):
            ctx.adapt(ctx.adapt(self.raw))

    def test_wrong_output_digest(self):
        with patch.object(ctx, "ADAPTED", ctx.SOURCE):
            with self.assertRaisesRegex(ValueError, "adapted patch"):
                ctx.adapt(self.raw)


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        INPUT = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()
