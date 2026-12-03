"""Regression tests for the exact LZ4 review, independent of CI archives."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dependency_kmi_gate import compare, diff, REQUIRED_CONFIG
import lz4_reviewed_admission as l

class Review(unittest.TestCase):
    def setUp(self):
        self.original,self.audit=l.read_review()
        self.c=copy.deepcopy(self.original)
        self.old={k:v[0][:] for k,v in self.c['changed_exports'].items()}
        self.new={k:v[1][:] for k,v in self.c['changed_exports'].items()}
        for name in self.audit['all_19_lz4_export_consumers']:
            if name not in self.old:
                self.old[name]=self.new[name]=['0x12345678','vmlinux','EXPORT_SYMBOL']
        self.old['ordinary']=self.new['ordinary']=['0x87654321','vmlinux','EXPORT_SYMBOL_GPL']
        self.c['export_count']=len(self.old)
        self.c['control']['linked_table_sha256']=l.canonical(self.old)
        self.c['candidate']['linked_table_sha256']=l.canonical(self.new)
        self.c['build_recipe_sha256']=l.recipe_fingerprint(l.WORKFLOW.read_text())
        self.c['port_contract_sha256']=l.digest(l.HERE/'lz4-r2-contract.json')
        self.cfg=dict(REQUIRED_CONFIG)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.a=Path(self.temp.name)/'control'
        self.b=Path(self.temp.name)/'candidate'
        self.layouts=[];self.objects=[]
        for label,p,table,n in (('control',self.a,self.old,0),('candidate',self.b,self.new,1)):
            e=self.c[label]
            (p/'lz4-kmi').mkdir(parents=True)
            shapes={name:[[4,name,64+n,[]]] for name in l.LAYOUT_NAMES}
            shapes.update({f'static_{i}':[[4,f'static_{i}',8,[]]] for i in range(33)})
            (p/'vmlinux.btf').write_bytes(b'test BTF')
            layout={'layouts':shapes,'missing_required':[],'missing_optional':[],
                    'multiple_definitions':[],'btf_sha256':l.digest(p/'vmlinux.btf')}
            self.layouts.append(layout)
            e.update(selected_layouts_sha256=l.canonical(shapes),selected_layout_count=35,
                     missing_optional=[],multiple_definitions=[],
                     reviewed_layout_sha256={k:l.canonical(shapes[k]) for k in l.LAYOUT_NAMES})
            crc={k:table[k][0] for k in self.audit['all_19_lz4_export_consumers']}
            obj={'status':'PASS','linked_mismatches':{},'object_export_counts':e['object_export_counts'],
                 'object_crc':crc}
            self.objects.append(obj)
            e['object_crc_sha256']=l.canonical(crc)
            e['symtypes_sha256']={}
            for stem in l.STEMS:
                f=p/'lz4-kmi'/f'{stem}.symtypes'
                f.write_text('s#dummy struct dummy { int member ; }\n')
                e['symtypes_sha256'][stem]=l.canonical(l.type_records(f))
                (p/'lz4-kmi'/f'.{stem}.o.cmd').write_text(''.join(f'#SYMVER {name} {crc[name]}\n' for name in l.port_contract()['exports'][stem]))
            for filename in e['evidence_files_sha256']:
                (p/filename).write_text(label+filename)
                e['evidence_files_sha256'][filename]=l.digest(p/filename)
        callers={'unreviewed_internal_state_or_removed_helper_hits':[],
                 'api_references':{'file.c':['LZ4_compress_HC']}}
        self.c['source_caller_count']=1
        self.write_candidate('lz4-callers.json',callers,True)
        host={'status':'PASS','block_decode_checks':2560}
        self.c['host_test_semantic_sha256']=l.canonical(host)
        self.write_candidate('lz4-host-tests.json',{**host,'max_static_or_bounded_host_stack_frame':{'baseline':536,'candidate':592}})
    def write_candidate(self,name,data,update_hash=False):
        f=self.b/name;f.write_text(json.dumps(data))
        if update_hash:self.c['candidate']['evidence_files_sha256'][name]=l.digest(f)
    def comparison(self):
        return compare(self.old,self.new,self.cfg,self.cfg,'lz4-1111')
    def gates(self):
        a,b=self.layouts
        return l.paired_checks(self.c,self.audit,self.a,self.b,self.old,self.new,self.comparison(),
                               a,b,diff(a['layouts'],b['layouts']),*self.objects)
    def test_real_consumer_report(self):
        self.assertTrue(all(l.consumer_checks(self.original,self.audit).values()))
    def test_exact_delta(self):
        self.assertFalse(self.comparison()['pass'])
        self.assertTrue(all(self.gates().values()),self.gates())
    def test_wrong_crc(self):
        name=next(iter(self.c['changed_exports']))
        self.new[name]=['0xdeadbeef',*self.new[name][1:]]
        self.assertFalse(self.gates()['lz4_review_exact_crc_pairs'])
    def test_extra_crc(self):
        self.new['ordinary']=['0x11111111',*self.new['ordinary'][1:]]
        self.assertFalse(self.gates()['lz4_review_exact_crc_pairs'])
    def test_added_removed_or_common_drift(self):
        self.new.pop('ordinary')
        self.assertFalse(self.gates()['lz4_review_exact_export_count'])
        self.new['ordinary']=self.old['ordinary']=['0x11111111','vmlinux','EXPORT_SYMBOL']
        self.assertTrue(self.gates()['lz4_review_exact_crc_pairs'])
        self.assertFalse(self.gates()['lz4_review_exact_linked_tables'])
    def test_export_metadata(self):
        name=next(iter(self.c['changed_exports']))
        self.new[name]=[self.new[name][0],'vmlinux','EXPORT_SYMBOL_GPL']
        self.assertFalse(self.gates()['lz4_review_exact_crc_pairs'])
    def test_config(self):
        c=compare(self.old,self.new,self.cfg,{**self.cfg,'CONFIG_MODVERSIONS':'n'},'lz4-1111')
        self.assertFalse(l.linked_checks(self.c,self.old,self.new,c)['lz4_review_config_unchanged'])
    def test_unrelated_btf(self):
        self.layouts[1]['layouts']['static_0'][0][2]+=8
        self.assertFalse(self.gates()['lz4_review_exact_btf_delta_names'])
    def test_reviewed_btf_drift(self):
        self.layouts[1]['layouts']['LZ4HC_CCtx_internal'][0][2]+=8
        self.assertFalse(self.gates()['lz4_review_candidate_exact_selected_btf'])
    def test_btf_raw_digest(self):
        (self.b/'vmlinux.btf').write_bytes(b'mutated')
        self.assertFalse(self.gates()['lz4_review_candidate_exact_selected_btf'])
    def test_source_tool_or_config(self):
        for name in ('source-files.sha256','clang-binaries.sha256','effective.config','lz4-source.json'):
            f=self.b/name;data=f.read_bytes()
            f.write_bytes(data+b'drift')
            self.assertFalse(self.gates()['lz4_review_candidate_exact_sources_config_tools'])
            f.write_bytes(data)
    def test_object_record_drift(self):
        f=self.b/'lz4-kmi/.lz4hc.o.cmd'
        f.write_text(f.read_text().replace('0x12345678','0x00000000',1))
        self.assertFalse(self.gates()['lz4_review_candidate_exact_objects'])
    def test_genksyms_type_graph(self):
        (self.b/'lz4-kmi/lz4hc.symtypes').write_text('s#dummy struct dummy { long member ; }\n')
        self.assertFalse(self.gates()['lz4_review_candidate_exact_genksyms'])
    def test_missing_type_graph(self):
        (self.b/'lz4-kmi/lz4.symtypes').unlink()
        with self.assertRaises(FileNotFoundError):self.gates()
    def test_unreviewed_caller(self):
        self.write_candidate('lz4-callers.json',{'unreviewed_internal_state_or_removed_helper_hits':[],
            'api_references':{'file.c':['LZ4_loadDictHC']}},True)
        self.assertFalse(self.gates()['lz4_review_no_unreviewed_source_consumers'])
    def test_host_test_omitted(self):
        self.write_candidate('lz4-host-tests.json',{'status':'PASS','max_static_or_bounded_host_stack_frame':{'baseline':536,'candidate':592}})
        self.assertFalse(self.gates()['lz4_review_full_host_tests'])
    def test_host_stack_regression(self):
        self.write_candidate('lz4-host-tests.json',{'status':'PASS','block_decode_checks':2560,
             'max_static_or_bounded_host_stack_frame':{'baseline':536,'candidate':65584}})
        self.assertFalse(self.gates()['lz4_review_full_host_tests'])
    def test_import_mismatch(self):
        self.audit['all_import_comparison']['vendor_boot_normal_load_closure']['candidate']['nonmatching']=1
        self.assertFalse(self.gates()['lz4_review_all_imports_match'])
    def test_direct_consumer(self):
        self.audit['all_19_lz4_export_consumers']['LZ4_loadDictHC']['undefined_references']=1
        self.assertFalse(self.gates()['lz4_review_no_direct_consumers'])
    def test_incomplete_coverage(self):
        self.audit['coverage']['boot_ramdisk_duplicate_matches']=398
        self.assertFalse(self.gates()['lz4_review_consumer_coverage'])
    def test_audit_hash_mismatch(self):
        p=Path(self.temp.name)/'audit.json';p.write_text(json.dumps(self.audit))
        with patch.object(l,'AUDIT',p),self.assertRaises(ValueError):l.read_review()
    def test_recipe_drift(self):
        self.c['build_recipe_sha256']='0'*64
        self.assertFalse(self.gates()['lz4_review_exact_build_recipe'])

if __name__=='__main__':unittest.main()
