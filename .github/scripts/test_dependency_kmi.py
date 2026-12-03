import json
from pathlib import Path
import struct
import tempfile
import unittest
from dependency_kmi_gate import compare, config, symvers, REQUIRED_CONFIG, paired, ECS_SHA, BUILD_TOOLS_SHA
from dependency_btf_layout import shape, read_btf
from dependency_btf_parser import BTF

class Gate(unittest.TestCase):
    def setUp(self):
        self.base={"alpha":["0x00000001","vmlinux","EXPORT_SYMBOL"],"beta":["0x00000002","vmlinux","EXPORT_SYMBOL_GPL","X"]}
        self.cfg={**REQUIRED_CONFIG,"CONFIG_CC_VERSION_TEXT":"old","CONFIG_SWAP":"y"}
    def test_equal(self):
        self.assertTrue(compare(self.base,self.base,self.cfg,self.cfg,"control")["pass"])
    def test_crc(self):
        x={**self.base,"alpha":["0x00000003","vmlinux","EXPORT_SYMBOL"]}
        self.assertFalse(compare(self.base,x,self.cfg,self.cfg,"control")["pass"])
    def test_removed(self):
        self.assertFalse(compare(self.base,{"alpha":self.base["alpha"]},self.cfg,self.cfg,"control")["pass"])
    def test_added(self):
        x={**self.base,"gamma":self.base["alpha"]}
        self.assertFalse(compare(self.base,x,self.cfg,self.cfg,"control")["pass"])
    def test_namespace(self):
        x={**self.base,"beta":["0x00000002","vmlinux","EXPORT_SYMBOL_GPL","Y"]}
        self.assertFalse(compare(self.base,x,self.cfg,self.cfg,"control")["pass"])
    def test_compiler_metadata(self):
        x={**self.cfg,"CONFIG_CC_VERSION_TEXT":"new"}
        self.assertTrue(compare(self.base,self.base,self.cfg,x,"clang-r614150")["pass"])
        self.assertFalse(compare(self.base,self.base,self.cfg,x,"ccache-refresh")["pass"])
    def test_config_unsafe(self):
        x={**self.cfg,"CONFIG_CGROUP_PIDS":"y"}
        self.assertFalse(compare(self.base,self.base,self.cfg,x,"clang-r614150")["pass"])
    def test_no_swap_change(self):
        x={**self.cfg,"CONFIG_SWAP":"n"}
        self.assertFalse(compare(self.base,self.base,self.cfg,x,"control")["pass"])
    def test_symvers_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"symvers"
            p.write_text("0x00000001 alpha vmlinux EXPORT_SYMBOL\n"*2)
            with self.assertRaises(ValueError): symvers(p)
    def test_empty_config(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"config";p.write_text("# empty\n")
            with self.assertRaises(ValueError): config(p)
    def test_paired(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for profile in ("control","ccache-refresh"):
                p=root/profile;p.mkdir()
                (p/"profile.txt").write_text(profile)
                (p/"historical-report.json").write_text('{"status":"PASS"}')
                (p/"effective.config").write_text("".join(f"{k}={v}\n" if v!="n" else f"# {k} is not set\n" for k,v in self.cfg.items()))
                (p/"vmlinux.symvers").write_text("".join(" ".join([v[0],k,*v[1:]])+"\n" for k,v in self.base.items()))
                (p/"btf-layouts.json").write_text(json.dumps({"missing_required":[],"layouts":{"task_struct":[[4,"task_struct",10,[]]]}}))
                for f in ("source-revisions.txt","source-files.sha256","source-top-level.sha256","afdo-sha256.txt","vpnhide-backend-revision.txt","clang-version.txt","clang-binaries.sha256","ccache-version.txt","ccache-source-revision.txt","ccache-binary.sha256","build-tools-revision.txt","build-tools-files.sha256"):
                    (p/f).write_text(profile if f.startswith("ccache") else "same")
                (p/"compiler-invocation.txt").write_text("clang" if profile=="control" else "/usr/local/bin/ccache clang")
                (p/"ccache-source-revision.txt").write_text("NOT_USED" if profile=="control" else ECS_SHA)
                (p/"build-tools-revision.txt").write_text(BUILD_TOOLS_SHA)
            out=root/"report.json"
            self.assertEqual(paired(root,"ccache-refresh",out),0)
            (root/"control"/"compiler-invocation.txt").write_text("/usr/local/bin/ccache clang")
            self.assertEqual(paired(root,"ccache-refresh",out),1)
            (root/"control"/"compiler-invocation.txt").write_text("clang")
            (root/"ccache-refresh"/"ccache-source-revision.txt").write_text("unknown")
            self.assertEqual(paired(root,"ccache-refresh",out),1)
            (root/"ccache-refresh"/"ccache-source-revision.txt").write_text(ECS_SHA)
            (root/"ccache-refresh"/"build-tools-revision.txt").write_text("unknown")
            self.assertEqual(paired(root,"ccache-refresh",out),1)
            (root/"ccache-refresh"/"build-tools-revision.txt").write_text(BUILD_TOOLS_SHA)
            (root/"ccache-refresh"/"source-files.sha256").write_text("drift")
            self.assertEqual(paired(root,"ccache-refresh",out),1)
            (root/"ccache-refresh"/"source-files.sha256").write_text("same")
            (root/"ccache-refresh"/"btf-layouts.json").write_text(json.dumps({"missing_required":[],"layouts":{"task_struct":[[4,"task_struct",11,[]]]}}))
            self.assertEqual(paired(root,"ccache-refresh",out),1)

def raw_btf(order):
    strings=b"\0int\0sample\0field\0"
    int_rec=struct.pack("<IIII",1,1<<24,4,0x01000020)
    # same struct with integer ID 1 or 2 depending on record ordering
    sr=struct.pack("<IIIIII",5,(4<<24)|1,4,12,1 if order==0 else 2,0)
    recs=int_rec+sr if order==0 else sr+int_rec
    return struct.pack("<HBBIIIII",0xeb9f,1,0,24,0,len(recs),len(recs),len(strings))+recs+strings

class Btf(unittest.TestCase):
    def test_reordered_ids_equal(self):
        self.assertEqual(shape(BTF(raw_btf(0)),2),shape(BTF(raw_btf(1)),1))
    def test_elf_read(self):
        raw=raw_btf(0)
        names=b"\0.shstrtab\0.BTF\0"
        shoff=64
        string_offset=64+3*64
        btf_offset=string_offset+len(names)
        hdr=struct.pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01"+b"\0"*9,2,183,1,0,0,shoff,0,64,0,0,64,3,1)
        null=bytes(64)
        section=lambda n,o,l:struct.pack("<IIQQQQIIQQ",n,1,0,0,o,l,0,0,1,0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"vmlinux";p.write_bytes(hdr+null+section(1,string_offset,len(names))+section(11,btf_offset,len(raw))+names+raw)
            self.assertEqual(read_btf(p),raw)

if __name__=="__main__": unittest.main()
