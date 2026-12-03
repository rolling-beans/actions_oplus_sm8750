#!/usr/bin/env python3
"""Fail-closed tests of LZ4 source and linked object evidence."""
import json
from pathlib import Path
import tempfile
import unittest

import lz4_r2 as l
from lz4_port_adapter import fix_kernel_macro_collisions
from dependency_kmi_gate import compare, REQUIRED_CONFIG

class Gates(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.a=self.root/'a';self.b=self.root/'b'
        self.a.mkdir();self.b.mkdir()
        self.c=l.contract()
        for p,k in ((self.a,'baseline'),(self.b,'candidate')):
            rows=self.c[k]
            l.dump(p/'lz4-source.json',rows)
            (p/'source-files.sha256').write_text(''.join(f'{v}  {n}\n' for n,v in rows.items() if not n.endswith('.S'))+'0'*64+'  kernel/other.c\n')
        l.dump(self.b/'lz4-port.json',{'status':'APPLIED_FOR_RESEARCH','upstream_commit':self.c['upstream_commit'],'host_tests_passed':True,'changed_paths':self.c['changed_paths'],'unreviewed_internal_state_or_removed_helper_hits':[]})
        l.dump(self.b/'lz4-host-tests.json',{'status':'PASS','kernel_macro_collision_stubs':['current','noinline']})
    def check(self):return l.paired_source_checks(self.a,self.b)[0]
    def test_exact(self):self.assertTrue(all(self.check().values()))
    def test_assembly_drift(self):
        p=self.b/'lz4-source.json';x=json.loads(p.read_text());x['lib/lz4/lz4armv8/lz4armv8.S']='a'*64;l.dump(p,x)
        self.assertFalse(self.check()['lz4_exact_sources_including_assembly'])
    def test_other_source(self):
        p=self.b/'source-files.sha256';p.write_text(p.read_text().replace('0'*64+'  kernel/other.c','1'*64+'  kernel/other.c'))
        self.assertFalse(self.check()['only_four_reviewed_lz4_source_files_changed'])
    def test_extra_lz4_drift(self):
        p=self.b/'source-files.sha256';p.write_text(p.read_text().replace(self.c['candidate']['lib/lz4/lz4.c'],'1'*64))
        self.assertFalse(self.check()['only_four_reviewed_lz4_source_files_changed'])
    def test_host_test_fail(self):
        l.dump(self.b/'lz4-host-tests.json',{'status':'FAIL'})
        self.assertFalse(self.check()['lz4_preflight_and_host_tests_passed'])
    def test_missing_macro_stub_evidence(self):
        l.dump(self.b/'lz4-host-tests.json',{'status':'PASS'})
        self.assertFalse(self.check()['lz4_preflight_and_host_tests_passed'])
    def test_kernel_macro_token_rename(self):
        original = ('U32 const current = 0;\n' * 2 +
                    'current += 1;\n' * 15 +
                    '/* current */\n// current\n"current";\n' +
                    'static __attribute__((noinline))')
        actual=fix_kernel_macro_collisions(original)
        self.assertEqual(actual.count('lz4CurrentIndex'),17)
        self.assertIn('/* current */\n// current\n"current";',actual)
        self.assertIn('static __attribute__((__noinline__))',actual)
    def test_kernel_macro_anchor_drift(self):
        with self.assertRaises(AssertionError):
            fix_kernel_macro_collisions('U32 const current = 0;')
    def test_strict_crc(self):
        cfg=dict(REQUIRED_CONFIG)
        self.assertFalse(compare({'x':['0x00000000','vmlinux','EXPORT_SYMBOL']},{'x':['0x00000001','vmlinux','EXPORT_SYMBOL']},cfg,cfg,'lz4-1111')['pass'])
    def object_evidence(self):
        e=self.root/'obj';e.mkdir();rows=[]
        for stem,names in self.c['exports'].items():
            (e/f'.{stem}.o.cmd').write_text(''.join(f'#SYMVER {n} 0x12345678\n' for n in names))
            (e/f'{stem}.symtypes').write_text('nonempty types\n')
            rows.extend(f'0x12345678\t{n}\tvmlinux\tEXPORT_SYMBOL\n' for n in names)
        sym=self.root/'symvers';sym.write_text(''.join(rows))
        return e,sym
    def test_object_link(self):
        e,s=self.object_evidence();self.assertEqual(l.linked(e,s),0)
    def test_object_crc_mismatch(self):
        e,s=self.object_evidence();s.write_text(s.read_text().replace('0x12345678','0x87654321',1))
        self.assertEqual(l.linked(e,s),1)
    def test_missing_object_export(self):
        e,s=self.object_evidence();p=e/'.lz4.o.cmd';p.write_text(p.read_text().split('\n',1)[1])
        with self.assertRaises(AssertionError):l.linked(e,s)
    def test_unreviewed_caller(self):
        k=self.root/'kernel';(k/'fs').mkdir(parents=True)
        (k/'fs'/'consumer.c').write_text('LZ4HC_searchExtDict();\n')
        self.assertEqual(l.scan(k)[0],[['fs/consumer.c',1,'LZ4HC_searchExtDict']])
if __name__=='__main__':unittest.main()
