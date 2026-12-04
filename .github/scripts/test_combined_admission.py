"""Fail-closed tests of predicted combined composition; no fake CI build."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import combined_admission as c
from dependency_kmi_gate import compare, diff, REQUIRED_CONFIG
from combined_recipe import legacy_text, extend

class Combined(unittest.TestCase):
    def setUp(self):
        self.contract,self.audit=c.read_contract()
        self.x=copy.deepcopy(self.contract)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.a=Path(self.temp.name)/'control';self.b=Path(self.temp.name)/'candidate'
        self.a.mkdir();self.b.mkdir()
        self.old={k:v[0][:] for k,v in self.x['changed_exports'].items()}
        self.new={k:v[1][:] for k,v in self.x['changed_exports'].items()}
        self.old['ordinary']=self.new['ordinary']=['0x12345678','vmlinux','EXPORT_SYMBOL']
        self.x['export_count']=len(self.old)
        self.x['old_table_sha256']=c.canonical(self.old)
        self.x['expected_table_sha256']=c.canonical(self.new)
        self.cfg0={**REQUIRED_CONFIG,**{k:v[0] for k,v in self.x['config_delta'].items()}}
        self.cfg1={**REQUIRED_CONFIG,**{k:v[1] for k,v in self.x['config_delta'].items()}}
        self.x['expected_config_sha256']=c.canonical(self.cfg1)
        self.src0={'ordinary.c':'0'*64,'lib/zstd/a.c':'1'*64,'lib/lz4/a.c':'2'*64}
        self.src1={**self.src0,'lib/zstd/a.c':'3'*64,'lib/lz4/a.c':'4'*64,'lib/zstd/new.h':'5'*64}
        self.x.update(source_count=len(self.src1),source_delta=diff(self.src0,self.src1),
            old_source_sha256=c.canonical(self.src0),expected_source_sha256=c.canonical(self.src1))
        self.write_manifest(self.a,self.src0);self.write_manifest(self.b,self.src1)
        for name in self.x['candidate_file_sha256']:
            (self.b/name).write_text(name)
            self.x['candidate_file_sha256'][name]=c.digest(self.b/name)
        for name in self.x['shared_file_sha256']:
            for p in (self.a,self.b):(p/name).write_text(name)
            self.x['shared_file_sha256'][name]=c.digest(self.a/name)
        for name in self.x['vpnhide_transition']['identity_files_sha256']:
            (self.a/name).write_text('old '+name)
            value=self.x['vpnhide_transition']['new_revision']+'\n' if name=='vpnhide-backend-revision.txt' else 'new '+name
            (self.b/name).write_text(value)
            self.x['vpnhide_transition']['identity_files_sha256'][name]=[c.digest(self.a/name),c.digest(self.b/name)]
        for name in self.x['clang_file_sha256']:
            (self.b/name).write_text(name)
            self.x['clang_file_sha256'][name]=c.digest(self.b/name)
        self.head='a'*40
        self.binary=self.b/'ecs';self.binary.write_bytes(b'actual binary')
        self.binary_hash=c.digest(self.binary)
        (self.b/'ccache-binary.sha256').write_text(self.binary_hash+'  /usr/local/bin/ccache\n')
        (self.b/'ccache-source-revision.txt').write_text(self.x['ecs_source_commit']+'\n')
        (self.b/'compiler-invocation.txt').write_text('/usr/local/bin/ccache clang\n')
        tail='Features: test\n'
        self.x['ecs_version_tail_sha256']=hashlib.sha256(tail.encode()).hexdigest()
        (self.b/'ccache-version.txt').write_text(f'ccache version {c.BRANCH}.{self.head[:8]}\n'+tail)
        self.layout0={'layouts':{n:[[4,n,8,[]]] for n in c.LAYOUTS}|{'ordinary':[[4,'ordinary',8,[]]]},'missing_required':[],'missing_optional':[],'multiple_definitions':[]}
        self.layout1=copy.deepcopy(self.layout0)
        for n in c.LAYOUTS:self.layout1['layouts'][n][0][2]=16
        self.x.update(layout_count=5,old_layout_sha256=c.canonical(self.layout0['layouts']),
            expected_layout_sha256=c.canonical(self.layout1['layouts']),missing_optional=[],multiple_definitions=[])
    def write_manifest(self,p,rows):
        (p/'source-files.sha256').write_text(''.join(f'{v}  {k}\n' for k,v in sorted(rows.items())))
    def linked(self):return c.linked_checks(self.x,self.old,self.new,self.cfg0,self.cfg1)
    def test_exact_contract(self):
        self.assertTrue(all(c.recipe_checks(self.contract).values()))
        self.assertTrue(all(c.consumer_checks(self.contract,self.audit).values()))
    def test_legacy_recipe_projection(self):
        text=c.WORKFLOW.read_text()
        self.assertEqual(c.recipe_fingerprint(text),self.contract['legacy_recipe_sha256'])
        self.assertEqual(c.raw_recipe_fingerprint(text),self.contract['raw_recipe_sha256'])
        self.assertNotEqual(c.recipe_fingerprint(text.replace('sudo fallocate -l 16G','sudo fallocate -l 15G',1)),self.contract['legacy_recipe_sha256'])
    def test_recipe_extension_drift(self):
        text=c.WORKFLOW.read_text().replace('== combined-r2 ]]; then','== unexpected-r2 ]]; then',1)
        with self.assertRaises(ValueError):legacy_text(text)
    def test_linked_expected(self):
        self.assertTrue(all(self.linked().values()))
        self.assertFalse(compare(self.old,self.new,self.cfg0,self.cfg1,c.PROFILE)['pass'])
    def test_extra_crc(self):
        self.new['ordinary']=['0x00000000','vmlinux','EXPORT_SYMBOL']
        self.assertFalse(self.linked()['combined_exact_crc_pairs'])
    def test_common_drift(self):
        self.old['ordinary']=self.new['ordinary']=['0x00000000','vmlinux','EXPORT_SYMBOL']
        self.assertTrue(self.linked()['combined_exact_crc_pairs'])
        self.assertFalse(self.linked()['combined_exact_linked_tables'])
    def test_wrong_approved_crc(self):
        k=next(iter(self.x['changed_exports']))
        self.new[k]=['0x00000000',*self.new[k][1:]]
        self.assertFalse(self.linked()['combined_exact_crc_pairs'])
    def test_config_drift(self):
        self.cfg1['CONFIG_MODVERSIONS']='n'
        self.assertFalse(self.linked()['combined_exact_config'])
        self.assertFalse(self.linked()['combined_exact_compiler_config_delta'])
    def test_exact_source(self):
        self.assertTrue(all(c.source_checks(self.x,self.a,self.b).values()))
    def test_unrelated_source(self):
        self.src1['ordinary.c']='6'*64
        self.write_manifest(self.b,self.src1)
        self.assertFalse(c.source_checks(self.x,self.a,self.b)['combined_exact_source_delta'])
    def test_port_evidence(self):
        (self.b/'lz4-callers.json').write_text('unexpected')
        self.assertFalse(c.source_checks(self.x,self.a,self.b)['combined_exact_library_port_and_caller_evidence'])
    def test_exact_tools(self):
        checks,h=c.tool_checks(self.x,self.a,self.b,self.head,self.binary)
        self.assertTrue(all(checks.values()));self.assertEqual(h,self.binary_hash)
    def test_vpnhide_revision_drift(self):
        (self.b/'vpnhide-backend-revision.txt').write_text(self.x['vpnhide_transition']['old_revision']+'\n')
        self.assertFalse(c.tool_checks(self.x,self.a,self.b,self.head)[0]['combined_exact_vpnhide_transition'])
    def test_vpnhide_source_provenance_drift(self):
        (self.b/'source-revisions.txt').write_text('unexpected')
        self.assertFalse(c.tool_checks(self.x,self.a,self.b,self.head)[0]['combined_exact_vpnhide_transition'])
    def test_unreviewed_vpnhide_step(self):
        from vpnhide310_transition import legacy_vpnhide_step
        text=c.WORKFLOW.read_text().replace('VPNHIDE_VERSION_CODE 30100','VPNHIDE_VERSION_CODE 30101',1)
        with self.assertRaises(ValueError):legacy_vpnhide_step(text)
    def test_ecs_binary_drift(self):
        self.binary.write_bytes(b'changed')
        self.assertFalse(c.tool_checks(self.x,self.a,self.b,self.head,self.binary)[0]['combined_ecs_binary_hash_recorded'])
    def test_ecs_version_stamp(self):
        self.assertFalse(c.tool_checks(self.x,self.a,self.b,'b'*40)[0]['combined_ecs_version_and_features'])
    def test_ecs_feature_drift(self):
        f=self.b/'ccache-version.txt';f.write_text(f.read_text()+'extra\n')
        self.assertFalse(c.tool_checks(self.x,self.a,self.b,self.head)[0]['combined_ecs_version_and_features'])
    def test_clang_drift(self):
        (self.b/'clang-binaries.sha256').write_text('unexpected')
        self.assertFalse(c.tool_checks(self.x,self.a,self.b,self.head)[0]['combined_exact_clang_binaries_and_version'])
    def test_exact_layout(self):
        self.assertTrue(all(c.layout_checks(self.x,self.layout0,self.layout1).values()))
    def test_unexpected_layout(self):
        self.layout1['layouts']['ordinary'][0][2]=16
        self.assertFalse(c.layout_checks(self.x,self.layout0,self.layout1)['combined_exact_btf_delta_names'])
    def test_reviewed_layout_drift(self):
        n=next(iter(c.LAYOUTS));self.layout1['layouts'][n][0][2]=32
        self.assertFalse(c.layout_checks(self.x,self.layout0,self.layout1)['combined_exact_btf_layouts'])
    def test_consumer_mismatch(self):
        self.audit['all_import_comparison']['normal_unique']['candidate']['nonmatching']=1
        self.assertFalse(c.consumer_checks(self.contract,self.audit)['predicted_all_imports_match'])
    def test_consumer_hash(self):
        f=self.b/'audit.json';f.write_text(json.dumps(self.audit))
        with patch.object(c,'AUDIT',f),self.assertRaises(ValueError):c.read_contract()

if __name__=='__main__':unittest.main()
