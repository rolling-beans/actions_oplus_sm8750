import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import dependency_versions as d

A='a'*40
B='b'*40

class Versions(unittest.TestCase):
    def test_branch_ref(self):
        self.assertEqual(d.choose_remote(A+'\trefs/heads/main','refs/heads/main'),A)
    def test_annotated_tag(self):
        tag='refs/tags/v3.1.0'
        self.assertEqual(d.choose_remote(A+'\t'+tag+'\n'+B+'\t'+tag+'^{}',tag),B)
    def test_lightweight_tag(self):
        tag='refs/tags/v3.1.0'
        self.assertEqual(d.choose_remote(A+'\t'+tag,tag),A)
    def test_unexpected_ref(self):
        with self.assertRaises(ValueError):d.choose_remote(A+'\trefs/heads/other','refs/heads/main')
    def test_duplicate_ref(self):
        with self.assertRaises(ValueError):d.choose_remote((A+'\trefs/heads/main\n')*2,'refs/heads/main')
    def test_bad_sha(self):
        with self.assertRaises(ValueError):d.choose_remote('main\trefs/heads/main','refs/heads/main')
    def test_release(self):
        self.assertEqual(d.stable_release({'tag_name':'v3.1.0','draft':False,'prerelease':False}),'v3.1.0')
    def test_prerelease_rejected(self):
        with self.assertRaises(ValueError):d.stable_release({'tag_name':'v3.2.0','draft':False,'prerelease':True})
    def test_shell_metacharacters_rejected(self):
        with self.assertRaises(ValueError):d.stable_release({'tag_name':'v3.1.0;echo bad','draft':False,'prerelease':False})
    def test_disabled_dynamic_components(self):
        inputs={'ksu_type':'KernelSU Next','SUSFS':False,'baseband_guard':False,'lto_type':'full'}
        self.assertEqual({k:d.enabled(k,inputs) for k in d.DYNAMIC},
            {'bakasu':False,'susfs':False,'nomount':True,'baseband_guard':False,'autofdo':False,'vpnhide':True})
    def test_resolve_each_ref_once(self):
        inputs={'ksu_type':'ReSukiSU','SUSFS':True,'baseband_guard':True,'lto_type':'thin'}
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp);env=w/'env';summary=w/'summary'
            def fake(*args,**kw):
                if args[0]=='curl':return json.dumps({'tag_name':'v3.1.0','draft':False,'prerelease':False,'published_at':'2026-12-03T19:19:54Z'})
                self.assertEqual(args[:3],('git','ls-remote','--exit-code'))
                return A+'\t'+args[4]
            with patch.dict(os.environ,{'BUILD_INPUTS_JSON':json.dumps(inputs),'GITHUB_ENV':str(env),'GITHUB_STEP_SUMMARY':str(summary)},clear=True),patch.object(d,'run',side_effect=fake) as call:
                d.resolve(w)
            self.assertEqual(call.call_count,7)
            rows=json.loads((w/'production-evidence/dynamic-resolved.json').read_text())
            self.assertEqual(set(rows),set(d.DYNAMIC))
            self.assertTrue(all(v['commit']==A for v in rows.values()))
            self.assertIn('VPNHIDE_TAG=v3.1.0',env.read_text())
            self.assertIn('AFDO_COMMIT='+A,env.read_text())
    def test_actual_checkout_not_a_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            subprocess.run(['git','init','-q',str(w)],check=True)
            subprocess.run(['git','-C',str(w),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-q','--allow-empty','-m','test'],check=True)
            row=d.repo_info(w)
            self.assertEqual(row['commit_count'],1)
            self.assertFalse(row['shallow'])
            self.assertEqual(d.repo_info(w,row['commit']),row)
            with self.assertRaises(ValueError):d.repo_info(w,A)
    def test_kbuild_version_not_zip_offset(self):
        lines=d.native_versions('-- BakaSU version code: 35304\n-- BakaSU version code: 35304\n-- BakaSU version name: v35304-8b98ae91@palaziks\n-- SUSFS_VERSION: v2.4.0\n')
        self.assertEqual(d.bakasu_driver_version(lines),'35304')
        self.assertIn('-- SUSFS_VERSION: v2.4.0',lines)
    def test_conflicting_native_versions(self):
        with self.assertRaises(ValueError):d.bakasu_driver_version(['-- BakaSU version code: 35304','-- BakaSU version code: 35303'])
    def test_stable_identity_allows_unshallow_only(self):
        x={'commit':A,'tree':B,'shallow':True,'commit_count':None,'describe':'old'}
        y={**x,'shallow':False,'commit_count':101,'describe':'new'}
        self.assertEqual(d.stable_identity(x),d.stable_identity(y))
        self.assertNotEqual(d.stable_identity(x),d.stable_identity({**y,'commit':B}))
if __name__=='__main__':unittest.main()
