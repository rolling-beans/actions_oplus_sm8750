"""Packaging gate tests; generated dummy image is never a release candidate."""
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import rc1_packager as p
import combined_admission as c

class Package(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.contract=p.read_contract()
        self.env={'GITHUB_REPOSITORY':'rolling-beans/actions_oplus_sm8750',
            'GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_REF':'refs/heads/'+c.RC_BRANCH,
            'GITHUB_REF_NAME':c.RC_BRANCH,'GITHUB_SHA':'a'*40,'GITHUB_RUN_ID':'123','GITHUB_RUN_ATTEMPT':'1'}
        self.identity={'head_sha':'a'*40,'run_id':'123','run_attempt':'1','branch':c.RC_BRANCH}
        self.report={'status':'PASS','profile':'combined-r2','admission':'EXACT_COMBINED_DELTA',
            'checks':{k:True for k in self.contract['expected_checks']},
            'control_reference':p.reference_record(),'boot_tested':False,'flash_authorized':False,
            'comparison':{'changed_exports':{str(k):None for k in range(16)}},
            'layout_delta':{str(k):None for k in range(4)},'source_delta':{str(k):None for k in range(38)}}
        self.image=self.root/'Image'
        data=bytearray(1024*1024);data[56:60]=b'ARM\x64';struct.pack_into('<Q',data,16,len(data)+4096)
        self.image.write_bytes(data)
        self.evidence=self.root/'evidence';self.evidence.mkdir()
        (self.evidence/'image.sha256').write_text(p.sha(self.image)+'  kout/arch/arm64/boot/Image\n')
        self.payload=self.root/'payload';self.payload.mkdir()
        # Small non-executable test fixtures, not the installer or a real Image.
        self.fixture=copy.deepcopy(self.contract)
        self.fixture['files']={}
        for name,mode in [('anykernel.sh','100755'),('tools/tool','100755'),('LICENSE','100644')]:
            f=self.payload/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text('fixture '+name)
            f.chmod(int(mode,8)&0o777)
            self.fixture['files'][name]={'sha256':p.sha(f),'size':f.stat().st_size,'mode':mode}
    def test_exact_identity(self):
        with patch.dict(os.environ,self.env,clear=True):self.assertEqual(p.ci_identity(),self.identity)
    def test_wrong_branch(self):
        with patch.dict(os.environ,{**self.env,'GITHUB_REF':'refs/heads/master'},clear=True):
            with self.assertRaises(ValueError):p.ci_identity()
    def test_wrong_event(self):
        with patch.dict(os.environ,{**self.env,'GITHUB_EVENT_NAME':'push'},clear=True):
            with self.assertRaises(ValueError):p.ci_identity()
    def test_full_report(self):
        self.assertEqual(p.checked_report(self.contract,self.report),self.report)
    def test_failed_check(self):
        self.report['checks'][self.contract['expected_checks'][0]]=False
        with self.assertRaises(ValueError):p.checked_report(self.contract,self.report)
    def test_missing_check(self):
        del self.report['checks'][self.contract['expected_checks'][0]]
        with self.assertRaises(ValueError):p.checked_report(self.contract,self.report)
    def test_wrong_control(self):
        self.report['control_reference']['artifact_id']=0
        with self.assertRaises(ValueError):p.checked_report(self.contract,self.report)
    def test_wrong_delta(self):
        self.report['comparison']['changed_exports']['extra']=None
        with self.assertRaises(ValueError):p.checked_report(self.contract,self.report)
    def test_image(self):
        self.assertEqual(p.image_info(self.image,self.evidence)['sha256'],p.sha(self.image))
    def test_image_changed(self):
        with self.image.open('ab') as f:f.write(b'x')
        with self.assertRaisesRegex(ValueError,'differs'):p.image_info(self.image,self.evidence)
    def test_image_magic(self):
        with self.image.open('r+b') as f:f.seek(56);f.write(b'fake')
        (self.evidence/'image.sha256').write_text(p.sha(self.image)+'  kout/arch/arm64/boot/Image\n')
        with self.assertRaisesRegex(ValueError,'ARM64'):p.image_info(self.image,self.evidence)
    def test_payload_exact(self):
        p.verify_payload(self.fixture,self.payload)
    def test_payload_extra_module(self):
        (self.payload/'zram.zip').write_text('unexpected')
        with self.assertRaises(ValueError):p.verify_payload(self.fixture,self.payload)
    def test_payload_mode(self):
        (self.payload/'anykernel.sh').chmod(0o644)
        with self.assertRaises(ValueError):p.verify_payload(self.fixture,self.payload)
    def test_payload_content(self):
        (self.payload/'anykernel.sh').write_text('unexpected')
        with self.assertRaises(ValueError):p.verify_payload(self.fixture,self.payload)
    def test_payload_symlink(self):
        (self.payload/'other').symlink_to(self.payload/'anykernel.sh')
        with self.assertRaises(ValueError):p.verify_payload(self.fixture,self.payload)
    def test_zip_content_and_modes(self):
        f=self.root/'fixture.zip'
        p.write_zip(self.fixture,self.payload,self.image,f,'UNIT TEST NOT A KERNEL')
        p.verify_zip(self.fixture,f,p.sha(self.image),'UNIT TEST NOT A KERNEL')
    def test_zip_extra_member(self):
        f=self.root/'fixture.zip'
        p.write_zip(self.fixture,self.payload,self.image,f,'test')
        with zipfile.ZipFile(f,'a') as z:z.writestr('zram.zip','unexpected')
        with self.assertRaises(ValueError):p.verify_zip(self.fixture,f,p.sha(self.image),'test')
    def test_zip_image_wrong_hash(self):
        f=self.root/'fixture.zip';p.write_zip(self.fixture,self.payload,self.image,f,'test')
        with self.assertRaises(ValueError):p.verify_zip(self.fixture,f,'0'*64,'test')
    def test_rc_ecs_stamp(self):
        self.assertIn(c.RC_BRANCH,c.APPROVED_BRANCHES)
        self.assertNotIn('master',c.APPROVED_BRANCHES)
        with self.assertRaisesRegex(ValueError,'branch'):
            c.tool_checks({},self.root,self.root,'a'*40,branch='master')

if __name__=='__main__':unittest.main()
