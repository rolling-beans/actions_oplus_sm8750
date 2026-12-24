#!/usr/bin/env python3
"""Finite models + isolated patch checks. No target execution or compilation."""
from itertools import product
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

PATCH = Path(__file__).resolve().parents[2] / "patches/dodge-6.6.164/optional"
SOURCE = None


def update(state, dirty, young):
    write, rdonly, swdirty, accessed = state
    return write, rdonly and not (dirty and write), swdirty or dirty, accessed or young


def mb_races(fail):
    # A and B attempt the same pair. Each precheck and check+publish is atomic.
    def step(published, phases, results):
        if phases == [3, 3]:
            yield results
        for i, stage in enumerate(phases):
            if stage == 3:
                continue
            next_phase = phases.copy()
            success = stage == 2 and not published
            res = results.copy()
            if stage in (0, 2) and published:
                res[i] = "busy"
            elif stage == 1 and fail[i]:
                res[i] = "oom"
            elif success:
                res[i] = "created"
            next_phase[i] = 3 if res[i] else stage + 1
            yield from step(published or success, next_phase, res)
    return step(False, [0, 0], ["", ""])


class Candidates(unittest.TestCase):
    def test_locked(self):
        # Exhaust reachable states over 16 observations, including HW dirty but
        # not yet SW dirty, and write-protected PTEs. True/False is the stop flag.
        for initial in product([False, True], repeat=4):
            cap = update(initial, True, True)
            states = {(initial, initial, False)}
            for _ in range(16):
                states = {(update(full, d, y), opt if done else update(opt, d, y),
                           done or update(opt, d, y) == cap)
                          for full, opt, done in states for d, y in product([False, True], repeat=2)}
                self.assertTrue(all(full == opt for full, opt, _ in states))

    def test_lockless_counterexample(self):
        # A dirty+young first PTE and a changed trailing PFN. Abstract validation
        # prefix versus full range. This is not a trace from the phone.
        for i in range(1, 16):
            pfn = list(range(16))
            pfn[i] += 1
            self.assertTrue(pfn[0] == 0)
            self.assertFalse(all(j == value for j, value in enumerate(pfn)))

    def test_reusable_bit(self):
        self.assertFalse(1 & (1 << 1))
        self.assertTrue((1 << 1) & (1 << 1))

    def test_duplicate_races(self):
        for fail in product([False, True], repeat=2):
            outcomes = list(mb_races(fail))
            self.assertTrue(outcomes)
            for pair in outcomes:
                self.assertEqual(pair.count("created"), 0 if all(fail) else 1)
                self.assertTrue("busy" not in pair or "created" in pair)

    def test_sources(self):
        if SOURCE is None:
            self.skipTest("Pass the unpatched R2 source directory to check patch application")
        with tempfile.TemporaryDirectory() as work:
            for path, sha, patch in [
                    ("arch/arm64/mm/contpte.c", "2855d388c74116f17c44d71384666e566d3a3668",
                     "arm64-contpte-locked-only.patch"),
                    ("fs/mbcache.c", "637e30744613549835e6646081a558be6d826626",
                     "mbcache-published-duplicates.patch")]:
                target = Path(work) / path
                target.parent.mkdir(parents=True, exist_ok=True)
                raw = (SOURCE / path).read_bytes()
                target.write_bytes(raw)
                self.assertEqual(sp.check_output(["git", "hash-object", target]).decode().strip(), sha)
                sp.run(["git", "apply", "--whitespace=error-all", PATCH / patch], cwd=work, check=True)
                post = target.read_bytes()
                if "contpte" in path:
                    marker = b"EXPORT_SYMBOL(contpte_ptep_get);"
                    self.assertEqual(raw[raw.index(marker):], post[post.index(marker):])
                    self.assertIn(b"pte_val(orig_pte) == pte_val(saturated)", post)
                else:
                    self.assertIn(b"set_bit(MBE_REUSABLE_B, &entry->e_flags)", post)
                    self.assertEqual(post.count(b"mb_cache_has_entry_locked(head, key, value)"), 2)
                    self.assertNotIn(b"req_list", post)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        SOURCE = Path(sys.argv.pop(1)).resolve()
    unittest.main()
