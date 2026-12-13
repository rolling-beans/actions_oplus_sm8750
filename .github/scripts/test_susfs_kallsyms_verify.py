import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import susfs_kallsyms_verify as v

A = 'a' * 40


class SourceVerification(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.w = Path(self.temp.name)
        self.root = self.w / 'kernel_workspace/common'
        self.src = self.root / 'scripts/kallsyms.c'
        self.src.parent.mkdir(parents=True)
        self.src.write_text('fixture source\n')
        self.link = self.src.with_name('link-vmlinux.sh')
        self.link.write_text('--ksu-susfs-symbol-hide\n')
        self.env = {'BUILD_INPUTS_JSON': json.dumps({'ksu_type':'ReSukiSU','SUSFS':True}),
                    'BAKA_SHA': A, 'SUSFS_SHA': A}
        self.resolved = {k:{'commit':A} for k in ('bakasu','susfs')}

    def verify(self, found):
        with patch.dict(os.environ,self.env,clear=True), \
             patch.object(v.d,'load_resolved',return_value=self.resolved), \
             patch.object(v.d,'run',return_value=A), \
             patch.object(v,'host_probe',return_value=found) as probe:
            v.source(self.w)
            probe.assert_called_once_with('fixture source\n', True)

    def snapshot(self):
        return {str(p.relative_to(self.root)):p.read_bytes()
                for p in self.root.rglob('*') if p.is_file()}

    def evidence(self):
        return json.loads((self.w/'experiment-evidence/susfs-kallsyms-source.json').read_text())

    def test_upstream_pass_without_source_changes(self):
        before = self.snapshot()
        self.verify(v.TARGET_COUNTS)
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.evidence()['status'],'PASS')

    def test_regression_fails_without_source_changes(self):
        before = self.snapshot()
        with self.assertRaisesRegex(RuntimeError,'no local correction applied'):
            self.verify(dict.fromkeys(v.CHECK_NAMES,0))
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.evidence()['status'],'FAIL')

    def test_wrong_checkout_fails_before_probe(self):
        before = self.snapshot()
        with patch.dict(os.environ,self.env,clear=True), \
             patch.object(v.d,'load_resolved',return_value=self.resolved), \
             patch.object(v.d,'run',return_value='b'*40), \
             patch.object(v,'host_probe') as probe:
            with self.assertRaisesRegex(RuntimeError,'unexpected bakasu checkout'):
                v.source(self.w)
            probe.assert_not_called()
        self.assertEqual(self.snapshot(),before)


if __name__ == '__main__':
    unittest.main()
