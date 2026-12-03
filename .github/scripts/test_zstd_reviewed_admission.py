import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dependency_kmi_gate import compare, diff, REQUIRED_CONFIG
import zstd_reviewed_admission as z


class ReviewedDelta(unittest.TestCase):
    def setUp(self):
        self.review,self.audit=z.read_review()
        self.c=copy.deepcopy(self.review)
        self.old={k:v[0] for k,v in self.c["changed_exports"].items()}
        self.new={k:v[1] for k,v in self.c["changed_exports"].items()}
        for name in self.audit["all_48_zstd_wrapper_consumers"]:
            if name not in self.old:
                self.old[name]=self.new[name]=["0x12345678","vmlinux","EXPORT_SYMBOL"]
        self.old["ordinary"]=self.new["ordinary"]=["0x87654321","vmlinux","EXPORT_SYMBOL_GPL"]
        self.c["export_count"]=len(self.old)
        self.c["control"]["linked_table_sha256"]=z.canonical(self.old)
        self.c["candidate"]["linked_table_sha256"]=z.canonical(self.new)
        self.cfg=dict(REQUIRED_CONFIG)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.a=Path(self.temp.name)/"control"
        self.b=Path(self.temp.name)/"candidate"
        self.layouts=[]
        self.objects=[]
        for kind,p,table,n in (("control",self.a,self.old,0),("candidate",self.b,self.new,1)):
            e=self.c[kind]
            (p/"zstd-kmi").mkdir(parents=True)
            shapes={"ZSTD_CCtx_s":[[4,"ZSTD_CCtx_s",64+n,[]]],
                    "ZSTD_DDict_s":[[4,"ZSTD_DDict_s",32+n,[]]],
                    "task_struct":[[4,"task_struct",256,[]]]}
            layout={"layouts":shapes,"missing_required":[],"missing_optional":[],"multiple_definitions":[]}
            self.layouts.append(layout)
            e.update(selected_layouts_sha256=z.canonical(shapes),selected_layout_count=3,
                     missing_optional=[],multiple_definitions=[],
                     reviewed_layout_sha256={k:z.canonical(shapes[k]) for k in self.c["layout_delta_names"]})
            obj={"status":"PASS","linked_mismatches":{},"object_export_counts":e["object_export_counts"],
                 "object_crc":{k:table[k][0] for k in self.audit["all_48_zstd_wrapper_consumers"]}}
            self.objects.append(obj)
            e["object_crc_sha256"]=z.canonical(obj["object_crc"])
            e["symtypes_sha256"]={}
            for stem in z.STEMS:
                f=p/"zstd-kmi"/f"{stem}.symtypes"
                f.write_text("s#dummy struct dummy { int member ; }\n")
                e["symtypes_sha256"][stem]=z.canonical(z.type_records(f))
            for filename in e["evidence_files_sha256"]:
                (p/filename).write_text(kind+filename)
                e["evidence_files_sha256"][filename]=z.digest(p/filename)

    def comparison(self):
        return compare(self.old,self.new,self.cfg,self.cfg,"zstd-160")

    def gates(self):
        a,b=self.layouts
        return z.paired_checks(self.c,self.audit,self.a,self.b,self.old,self.new,self.comparison(),
                               a,b,diff(a["layouts"],b["layouts"]),*self.objects)

    def test_real_consumer_report(self):
        self.assertTrue(all(z.consumer_checks(self.review,self.audit).values()))

    def test_exact_delta(self):
        self.assertFalse(self.comparison()["pass"])  # strict gate is still strict
        self.assertTrue(all(self.gates().values()),self.gates())

    def test_wrong_crc(self):
        s=next(iter(self.c["changed_exports"]))
        self.new[s]=["0xdeadbeef",*self.new[s][1:]]
        self.assertFalse(self.gates()["review_linked_exact_crc_pairs"])

    def test_additional_crc(self):
        self.new["ordinary"]=["0x11111111",*self.new["ordinary"][1:]]
        self.assertFalse(self.gates()["review_linked_exact_crc_pairs"])

    def test_added_or_removed_symbol(self):
        self.new.pop("ordinary")
        self.assertFalse(self.gates()["review_linked_exact_count"])

    def test_wrong_old_table(self):
        self.old["ordinary"]=self.new["ordinary"]=["0x11111111",*self.new["ordinary"][1:]]
        self.assertTrue(self.gates()["review_linked_exact_crc_pairs"])
        self.assertFalse(self.gates()["review_linked_exact_tables"])

    def test_metadata_change(self):
        s=next(iter(self.c["changed_exports"]))
        self.new[s]=[self.new[s][0],"vmlinux","EXPORT_SYMBOL_GPL"]
        self.assertFalse(self.gates()["review_linked_exact_crc_pairs"])

    def test_unchanged_old_delta_rejected(self):
        s=next(iter(self.c["changed_exports"]))
        self.new[s]=self.old[s]
        self.assertFalse(self.gates()["review_linked_exact_crc_pairs"])

    def test_configuration_delta(self):
        cmp=compare(self.old,self.new,self.cfg,{**self.cfg,"CONFIG_MODVERSIONS":"n"},"zstd-160")
        self.assertFalse(z.linked_checks(self.c,self.old,self.new,cmp)["review_linked_config_unchanged"])

    def test_extra_btf_change(self):
        self.layouts[1]["layouts"]["task_struct"][0][2]+=8
        self.assertFalse(self.gates()["review_btf_exact_delta_names"])
        self.assertFalse(self.gates()["review_candidate_exact_selected_btf"])

    def test_wrong_reviewed_btf(self):
        self.layouts[1]["layouts"]["ZSTD_CCtx_s"][0][2]+=8
        self.assertFalse(self.gates()["review_candidate_exact_selected_btf"])

    def test_source_tool_or_config_drift(self):
        for name in ("source-files.sha256","clang-binaries.sha256","effective.config"):
            p=self.b/name; data=p.read_bytes()
            p.write_bytes(data+b"drift")
            self.assertFalse(self.gates()["review_candidate_exact_sources_config_tools"])
            p.write_bytes(data)

    def test_object_drift(self):
        self.objects[1]["object_crc"][next(iter(self.objects[1]["object_crc"]))]="0x00000000"
        self.assertFalse(self.gates()["review_candidate_exact_objects"])

    def test_type_graph_drift(self):
        p=self.b/"zstd-kmi/zstd_compress_module.symtypes"
        p.write_text("s#dummy struct dummy { long member ; }\n")
        self.assertFalse(self.gates()["review_candidate_exact_genksyms"])

    def test_missing_type_graph(self):
        (self.b/"zstd-kmi/zstd_common_module.symtypes").unlink()
        with self.assertRaises(FileNotFoundError): self.gates()

    def test_consumer_import_mismatch(self):
        self.audit["all_import_comparison"]["normal_unique"]["candidate"]["nonmatching"]=1
        self.assertFalse(self.gates()["review_consumer_all_imports_match"])

    def test_consumer_ref(self):
        self.audit["all_48_zstd_wrapper_consumers"][next(iter(self.audit["all_48_zstd_wrapper_consumers"]))]["undefined_references"]=1
        self.assertFalse(self.gates()["review_consumer_no_direct_zstd_refs"])

    def test_incomplete_coverage(self):
        self.audit["boot_ramdisk_duplicate_matches"]=398
        self.assertFalse(self.gates()["review_consumer_coverage"])

    def test_audit_hash_mismatch(self):
        p=Path(self.temp.name)/"audit.json"
        p.write_text(json.dumps(self.audit))
        with patch.object(z,"AUDIT",p),self.assertRaises(ValueError): z.read_review()


if __name__=="__main__":unittest.main()
