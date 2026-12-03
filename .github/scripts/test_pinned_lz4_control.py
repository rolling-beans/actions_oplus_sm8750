#!/usr/bin/env python3
"""Regression tests: pinned control is immutable, explicit and fail closed."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import pinned_lz4_control as p
from lz4_r2 import LZ4_REQUIRED

class PinnedControl(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.pin=p.read_pin()
        self.artifact={
            "id":self.pin["artifact_id"],"name":self.pin["artifact_name"],
            "expired":False,"digest":"sha256:"+self.pin["archive_sha256"],
            "workflow_run":{"id":self.pin["run_id"],"head_sha":self.pin["head_sha"],
                            "head_branch":self.pin["branch"],"repository_id":self.pin["repository_id"],
                            "head_repository_id":self.pin["repository_id"]}}
        self.job={"id":self.pin["job_id"],"run_id":self.pin["run_id"],"head_sha":self.pin["head_sha"],
                  "name":"build (control)","status":"completed","conclusion":"success",
                  "steps":[{"name":s,"conclusion":"success"} for s in self.pin["required_job_steps"]]}
    def test_metadata(self):
        p.verify_metadata(self.pin,self.artifact,self.job)
    def test_expired(self):
        self.artifact["expired"]=True
        with self.assertRaises(ValueError):p.verify_metadata(self.pin,self.artifact,self.job)
    def test_wrong_origin(self):
        self.artifact["workflow_run"]["head_sha"]="a"*40
        with self.assertRaises(ValueError):p.verify_metadata(self.pin,self.artifact,self.job)
    def test_failed_control(self):
        self.job["conclusion"]="failure"
        with self.assertRaises(ValueError):p.verify_metadata(self.pin,self.artifact,self.job)
    def test_missing_step(self):
        self.job["steps"].pop()
        with self.assertRaises(ValueError):p.verify_metadata(self.pin,self.artifact,self.job)
    def test_digest_metadata(self):
        self.artifact["digest"]="sha256:"+"0"*64
        with self.assertRaises(ValueError):p.verify_metadata(self.pin,self.artifact,self.job)
    def evidence(self):
        files={"profile.txt":b"control\n","historical-report.json":b'{"status":"PASS"}',
            "lz4-kmi/linked-report.json":json.dumps({"status":"PASS","linked_mismatches":{},"object_crc":{str(k):"0x12345678" for k in range(19)}}).encode(),
            "btf-layouts.json":json.dumps({"missing_required":[],"layouts":{k:[] for k in LZ4_REQUIRED}}).encode()}
        archive=self.root/"control.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for n,v in files.items():z.writestr("experiment-evidence/"+n,v)
        pin=copy.deepcopy(self.pin)
        pin["archive_sha256"]=p.sha(archive)
        pin["evidence_sha256"]={n:hashlib.sha256(v).hexdigest() for n,v in files.items()}
        return archive,pin
    def test_exact_archive(self):
        archive,pin=self.evidence()
        p.extract_verified(archive,self.root/"control",pin)
        p.verify_evidence(self.root/"control",pin)
    def test_changed_archive(self):
        archive,pin=self.evidence()
        with archive.open("ab") as f:f.write(b"x")
        with self.assertRaises(ValueError):p.extract_verified(archive,self.root/"control",pin)
    def test_mutated_evidence(self):
        archive,pin=self.evidence()
        root=self.root/"control"
        p.extract_verified(archive,root,pin)
        (root/"profile.txt").write_text("candidate")
        with self.assertRaises(ValueError):p.verify_evidence(root,pin)
    def test_missing_evidence(self):
        archive,pin=self.evidence()
        root=self.root/"control"
        p.extract_verified(archive,root,pin)
        (root/"historical-report.json").unlink()
        with self.assertRaises(ValueError):p.verify_evidence(root,pin)
    def test_path_escape(self):
        archive,pin=self.evidence()
        with zipfile.ZipFile(archive,"a") as z:z.writestr("experiment-evidence/../escape","x")
        pin["archive_sha256"]=p.sha(archive)
        with self.assertRaises(ValueError):p.extract_verified(archive,self.root/"control",pin)
    def test_recipe_drift(self):
        # Do not require the current recipe to equal the pin in a unit
        # test: intentionally changed recipes must permit a fresh control.
        text=(p.HERE.parents[1]/p.WORKFLOW).read_text()
        original=p.recipe_fingerprint(text)
        mutated=text.replace('sudo fallocate -l 16G','sudo fallocate -l 15G',1)
        self.assertNotEqual(mutated,text)
        self.assertNotEqual(p.recipe_fingerprint(mutated),original)
    def test_checkout_recipe_drift(self):
        src=(p.HERE.parents[1]/p.WORKFLOW).read_text()
        path=self.root/p.WORKFLOW
        path.parent.mkdir(parents=True)
        path.write_text(src)
        pin=copy.deepcopy(self.pin)
        pin["build_recipe_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"build recipe drift"):
            p.verify_checkout(self.root,pin)
    def test_preflight_marker(self):
        r={"status":"PASS","control_run":self.pin["run_id"],
           "control_artifact":self.pin["artifact_id"],
           "control_archive_sha256":self.pin["archive_sha256"],
           "checks":{k:True for k in p.PREFLIGHT_CHECKS}}
        f=self.root/"pinned-control-preflight.json"
        f.write_text(json.dumps(r))
        self.assertTrue(p.check_preflight(self.root,self.pin))
        key=next(iter(p.PREFLIGHT_CHECKS))
        r["checks"][key]=False;f.write_text(json.dumps(r))
        self.assertFalse(p.check_preflight(self.root,self.pin))
        del r["checks"][key];r["checks"]["unexpected"]=True;f.write_text(json.dumps(r))
        self.assertFalse(p.check_preflight(self.root,self.pin))
if __name__=="__main__":unittest.main()
