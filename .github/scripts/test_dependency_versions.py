import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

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
                self.assertEqual(args[:3],('git','ls-remote','--exit-code'))
                return A+'\t'+args[4]
            with patch.dict(os.environ,{'BUILD_INPUTS_JSON':json.dumps(inputs),'GITHUB_ENV':str(env),'GITHUB_STEP_SUMMARY':str(summary)},clear=True),patch.object(d,'run',side_effect=fake) as call, patch.object(d,'latest_vpnhide_release',return_value={'tag_name':'v3.1.0','draft':False,'prerelease':False,'published_at':'2026-12-03T19:19:54Z'}) as release:
                d.resolve(w)
            self.assertEqual(call.call_count,6)
            release.assert_called_once_with()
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

class ReleaseAPI(unittest.TestCase):
    release = {'tag_name':'v3.1.1','draft':False,'prerelease':False,'published_at':'2026-12-12T00:00:00Z'}

    def response(self):
        return io.BytesIO(json.dumps(self.release).encode())

    def error(self, code, headers=None, message=''):
        return d.urllib.error.HTTPError(d.VPNHIDE_RELEASE_URL, code, 'error',
            headers or {}, io.BytesIO(json.dumps({'message':message}).encode()))

    def check_request(self, token):
        opener = Mock()
        opener.open.return_value = self.response()
        with patch.dict(os.environ, {'GITHUB_TOKEN':token} if token else {}, clear=True), \
             patch.object(d.urllib.request, 'build_opener', return_value=opener) as factory:
            self.assertEqual(d.latest_vpnhide_release(), self.release)
        self.assertIsInstance(factory.call_args.args[0], d.NoRedirect)
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, d.VPNHIDE_RELEASE_URL)
        self.assertEqual(request.get_header('Authorization'), 'Bearer '+token if token else None)
        self.assertEqual(opener.open.call_args.kwargs['timeout'], 30)

    def test_authenticated_request(self):
        self.check_request('test-credential')

    def test_anonymous_local_request(self):
        self.check_request('')

    def test_redirect_not_followed(self):
        self.assertIsNone(d.NoRedirect().redirect_request(None,None,302,'',{},'https://example.invalid'))

    def test_primary_limit_reset(self):
        opener = Mock()
        opener.open.side_effect = [self.error(403, {'X-RateLimit-Remaining':'0','X-RateLimit-Reset':'105'}), self.response()]
        with patch.object(d.urllib.request,'build_opener',return_value=opener), patch.object(d.time,'time',return_value=100), patch.object(d.time,'sleep') as sleep:
            self.assertEqual(d.latest_vpnhide_release(),self.release)
        sleep.assert_called_once_with(6)

    def test_retry_after(self):
        opener = Mock()
        opener.open.side_effect = [self.error(429, {'Retry-After':'12'}), self.response()]
        with patch.object(d.urllib.request,'build_opener',return_value=opener), patch.object(d.time,'sleep') as sleep:
            self.assertEqual(d.latest_vpnhide_release(),self.release)
        sleep.assert_called_once_with(12)

    def test_secondary_limit_backoff(self):
        opener = Mock()
        opener.open.side_effect = [self.error(403,message='secondary rate limit'), self.error(403,message='secondary rate limit'), self.response()]
        with patch.object(d.urllib.request,'build_opener',return_value=opener), patch.object(d.time,'sleep') as sleep:
            self.assertEqual(d.latest_vpnhide_release(),self.release)
        self.assertEqual([x.args[0] for x in sleep.call_args_list],[60,120])

    def test_forbidden_not_retried(self):
        opener = Mock()
        opener.open.side_effect = self.error(403,message='Resource not accessible by integration')
        with patch.object(d.urllib.request,'build_opener',return_value=opener), patch.object(d.time,'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError,'token cannot access resource'):
                d.latest_vpnhide_release()
        opener.open.assert_called_once()
        sleep.assert_not_called()

    def test_excessive_wait_fails_closed(self):
        opener = Mock()
        opener.open.side_effect = self.error(429,{'Retry-After':'300'})
        with patch.object(d.urllib.request,'build_opener',return_value=opener), patch.object(d.time,'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError,'stopping without selecting a stale release'):
                d.latest_vpnhide_release()
        opener.open.assert_called_once()
        sleep.assert_not_called()

    def test_transient_failures_bounded(self):
        opener = Mock()
        opener.open.side_effect = [d.urllib.error.URLError('timeout'), self.error(503), self.error(503)]
        with patch.object(d.urllib.request,'build_opener',return_value=opener), patch.object(d.time,'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError,'HTTP 503'):
                d.latest_vpnhide_release()
        self.assertEqual(opener.open.call_count,3)
        self.assertEqual([x.args[0] for x in sleep.call_args_list],[1,2])


if __name__=='__main__':unittest.main()
