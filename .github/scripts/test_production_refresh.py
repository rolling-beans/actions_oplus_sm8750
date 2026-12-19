import copy
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import production_refresh as p

class Production(unittest.TestCase):
    def setUp(self):
        self.c=p.read_contract()
        self.inputs=copy.deepcopy(self.c['default_inputs'])
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def test_default(self):
        self.assertTrue(p.select_inputs(self.c,self.inputs)['reviewed_default'])
    def test_release_and_external_lkm_do_not_change_kernel_profile(self):
        self.inputs.update(github_release=True,ksumi_lkm=True)
        self.assertTrue(p.select_inputs(self.c,self.inputs)['reviewed_default'])
    def test_alternate_ksu(self):
        self.inputs['ksu_type']='KernelSU Next'
        x=p.select_inputs(self.c,self.inputs)
        self.assertFalse(x['reviewed_default']);self.assertIn('ksu_type',x['kernel_input_differences'])
    def test_alt_lto(self):
        self.inputs['lto_type']='full'
        self.assertEqual(p.select_inputs(self.c,self.inputs)['profile'],p.OTHER)
    def test_alt_boolean(self):
        self.inputs['lz4_enable']=False
        self.assertFalse(p.select_inputs(self.c,self.inputs)['reviewed_default'])
    def test_missing_input(self):
        del self.inputs['SUSFS']
        with self.assertRaises(ValueError):p.select_inputs(self.c,self.inputs)
    def test_unknown_input(self):
        self.inputs['extra']=True
        with self.assertRaises(ValueError):p.select_inputs(self.c,self.inputs)
    def test_bad_input_type(self):
        self.inputs['SUSFS']='true'
        with self.assertRaises(ValueError):p.select_inputs(self.c,self.inputs)
    def sample_config(self):
        return b'CONFIG_MODVERSIONS=y\nCONFIG_VPNHIDE=y\n# CONFIG_BPF_STREAM_PARSER is not set\nCONFIG_IKCONFIG=y\nCONFIG_IKCONFIG_PROC=y\nCONFIG_IP6_NF_NAT=y\n'
    def test_config_projection(self):
        f=self.root/'config';f.write_bytes(self.sample_config())
        c=copy.deepcopy(self.c);c['config_raw_sha256']=p.digest(f);c['config_canonical_sha256']=p.canonical(p.config(f))
        self.assertTrue(all(p.config_checks(c,f,p.select_inputs(c,self.inputs)).values()))
        f.write_bytes(self.sample_config().replace(b'CONFIG_IP6_NF_NAT=y',b'CONFIG_IP6_NF_NAT=n'))
        checks=p.config_checks(c,f,p.select_inputs(c,self.inputs))
        self.assertFalse(checks['config_requested_ipv6_nat'])
        self.assertFalse(checks['exact_rc2_build_config'])
    def test_exact_removed_disabled_symbol_transition(self):
        f=self.root/'config'
        before=self.sample_config()+b'# CONFIG_KSU_TOOLKIT_SUPPORT is not set\n'
        after=self.sample_config()
        c=copy.deepcopy(self.c)
        f.write_bytes(before)
        c.update(config_raw_sha256=p.digest(f),config_canonical_sha256=p.canonical(p.config(f)))
        f.write_bytes(after)
        c['config_transition'].update(config_raw_sha256=p.digest(f),
                                      config_canonical_sha256=p.canonical(p.config(f)))
        selection=p.select_inputs(c,self.inputs)
        for raw in (before,after):
            with self.subTest(accepted=raw):
                f.write_bytes(raw)
                self.assertTrue(all(p.config_checks(c,f,selection).values()))
        for raw in (
            after+b'CONFIG_KSU_TOOLKIT_SUPPORT=y\n',
            after.replace(b'CONFIG_VPNHIDE=y',b'CONFIG_VPNHIDE=n'),
            after.replace(b'CONFIG_MODVERSIONS=y\n',b''),
            after+b'# CONFIG_UNREVIEWED is not set\n',
            after+b'\n',
        ):
            with self.subTest(rejected=raw):
                f.write_bytes(raw)
                self.assertFalse(p.config_checks(c,f,selection)['exact_rc2_build_config'])
        # Raw and canonical hashes must match the SAME approved identity.
        f.write_bytes(after)
        c['config_transition']['config_canonical_sha256']=c['config_canonical_sha256']
        self.assertFalse(p.config_checks(c,f,selection)['exact_rc2_build_config'])
        # Even with matching hashes, the transition cannot enable its symbol.
        f.write_bytes(after+b'CONFIG_KSU_TOOLKIT_SUPPORT=y\n')
        c['config_transition'].update(config_raw_sha256=p.digest(f),
                                      config_canonical_sha256=p.canonical(p.config(f)))
        self.assertFalse(p.config_checks(c,f,selection)['exact_rc2_build_config'])
    def make_nonbootable_fixture(self,raw,magic=True,duplicate=False):
        data=bytearray(1024*1024)
        if magic:data[56:60]=b'ARM\x64'
        config=b'IKCFG_ST'+gzip.compress(raw)+b'IKCFG_ED'
        data[4096:4096+len(config)]=config
        if duplicate:data[65536:65536+len(config)]=config
        f=self.root/'NONBOOTABLE-TEST-IMAGE';f.write_bytes(data);return f
    def test_extract_exact_ikconfig(self):
        f=self.make_nonbootable_fixture(self.sample_config())
        self.assertEqual(p.embedded_config(f),self.sample_config())
    def test_extract_masked_ikconfig(self):
        f=self.make_nonbootable_fixture(self.sample_config().replace(b'NAT=y',b'NAT=n'))
        self.assertNotEqual(p.embedded_config(f),self.sample_config())
    def test_bad_image_magic(self):
        f=self.make_nonbootable_fixture(self.sample_config(),magic=False)
        with self.assertRaises(ValueError):p.embedded_config(f)
    def test_duplicate_ikconfig(self):
        f=self.make_nonbootable_fixture(self.sample_config(),duplicate=True)
        with self.assertRaises(ValueError):p.embedded_config(f)
    def test_exact_source_transition_scope(self):
        self.assertEqual(self.c['expected_source_count'],45412)
        self.assertEqual(set(self.c['source_transition']),{'kernel/Makefile','kernel/Makefile.orig'})
        self.assertEqual(self.c['source_transition']['kernel/Makefile.orig'],
                         [self.c['source_transition']['kernel/Makefile'][1],None])
    def test_source_drift_diagnostic_only(self):
        c=copy.deepcopy(self.c)
        e=self.root/'evidence';e.mkdir()
        makefile=self.root/'Makefile';makefile.write_text('reviewed original')
        h=p.digest(makefile)
        rows={'kernel/Makefile':h,'unrelated/Makefile':'f'*64}
        c.update(expected_source_count=2,expected_source_sha256=p.canonical(rows))
        for name,key in (('source-revisions.txt','source_revisions_sha256'),
                         ('source-top-level.sha256','source_top_level_sha256')):
            (e/name).write_text(name);c[key]=p.digest(e/name)
        f=e/'source-files.sha256'
        def write(entries):
            f.write_text(''.join(f'{v}  {k}\n' for k,v in sorted(entries.items())))
        write(rows)
        self.assertTrue(all(p.source_checks(c,e,makefile).values()))
        self.assertTrue(p.source_diagnostics(c,e)['matches_reference'])
        write({**rows,'new-driver/file.c':'a'*64})
        self.assertTrue(all(p.source_checks(c,e,makefile).values()))
        self.assertFalse(p.source_diagnostics(c,e)['matches_reference'])
    def test_manifest_makefile_mismatch_rejected(self):
        e=self.root/'evidence';e.mkdir()
        makefile=self.root/'Makefile';makefile.write_text('reviewed original')
        (e/'source-files.sha256').write_text('0'*64+'  kernel/Makefile\n')
        self.assertFalse(p.source_checks(self.c,e,makefile)['prepared_source_manifest_recorded'])
    def test_ikconfig_reporting_patch_rejected(self):
        e=self.root/'evidence';e.mkdir()
        makefile=self.root/'Makefile';makefile.write_text('define config_fix\n')
        (e/'source-files.sha256').write_text(p.digest(makefile)+'  kernel/Makefile\n')
        self.assertFalse(p.source_checks(self.c,e,makefile)['ipv6_nat_reporting_patch_not_present'])
    def test_type_records_duplicates(self):
        f=self.root/'types';f.write_text('foo a\nfoo b\n')
        with self.assertRaises(ValueError):p.type_records(f)
if __name__=='__main__':unittest.main()
