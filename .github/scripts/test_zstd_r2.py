import json
from pathlib import Path
import tempfile
import unittest
from zstd_r2 import read_contract, paired_source_checks, callers, require, linked

class SourceGate(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.a=self.root/"control"; self.a.mkdir()
        self.b=self.root/"zstd"; self.b.mkdir()
        self.c=read_contract()
        self.base={**self.c["baseline"],"kernel/sched/fair.c":"1"*64}
        self.cand={**self.c["candidate"],"kernel/sched/fair.c":"1"*64}
        self.write(self.a,self.base); self.write(self.b,self.cand)
        (self.b/"zstd-port.json").write_text(json.dumps({
            "status":"APPLIED_FOR_RESEARCH","host_tests_passed":True,
            "applied":True,"source_callers":[],"upstream_commit":self.c["zstd_commit"],
            "candidate_manifest_sha256":self.c["candidate_manifest_sha256"]}))
    def write(self,path,rows):
        (path/"source-files.sha256").write_text("".join(f"{h}  {p}\n" for p,h in sorted(rows.items())))
    def test_exact(self):
        gates,delta=paired_source_checks(self.a,self.b)
        self.assertTrue(all(gates.values()))
        self.assertEqual(len(delta),33)
    def test_unrelated_drift(self):
        self.cand["kernel/sched/fair.c"]="2"*64; self.write(self.b,self.cand)
        self.assertFalse(paired_source_checks(self.a,self.b)[0]["all_other_captured_source_files_unchanged"])
    def test_modified_candidate(self):
        self.cand["lib/zstd/common/mem.h"]="3"*64; self.write(self.b,self.cand)
        self.assertFalse(paired_source_checks(self.a,self.b)[0]["zstd_candidate_exact_reviewed_source"])
    def test_missing_caller_gate(self):
        (self.b/"zstd-port.json").write_text("{}")
        self.assertFalse(paired_source_checks(self.a,self.b)[0]["zstd_preflight_and_caller_gate"])
    def test_calls(self):
        p=self.root/"kernel"
        (p/"lib/zstd").mkdir(parents=True)
        (p/"include/linux").mkdir(parents=True)
        (p/"drivers").mkdir()
        (p/"lib/zstd/foo.c").write_text("ZSTD_compressSequencesAndLiterals")
        (p/"include/linux/zstd.h").write_text("zstd_compress_sequences_and_literals")
        self.assertEqual(callers(p),[])
        (p/"drivers/foo.c").write_text("/* test */\nzstd_compress_sequences_and_literals(x);")
        self.assertEqual(callers(p),[{"file":"drivers/foo.c","line":2,"api":"zstd_compress_sequences_and_literals"}])
    def test_require(self):
        with self.assertRaises(ValueError): require({"a":"2"},{"a":"1"},"test")
    def test_linked_crc(self):
        p=self.root/"object";p.mkdir()
        final=[]
        i=0
        for stem,names in self.c["wrapper_exports"].items():
            records=[]
            for name in names:
                i+=1
                records.append(f"#SYMVER {name} 0x{i:08x}\n")
                final.append(f"0x{i:08x}\t{name}\tvmlinux\tEXPORT_SYMBOL\n")
            (p/f".{stem}.o.cmd").write_text("".join(records))
            (p/f"{stem}.symtypes").write_text("".join(f"{n} void {n} ( void )\n" for n in names))
        v=self.root/"symvers"
        v.write_text("".join(final))
        self.assertEqual(linked(p,v),0)
        v.write_text(v.read_text().replace("0x00000002","0x000000ff"))
        self.assertEqual(linked(p,v),1)

if __name__=="__main__": unittest.main()
