#!/usr/bin/env python3
"""Fail-closed historical export comparison and same-run single-variable gate."""
import hashlib
import json
from pathlib import Path
import re
import sys

REFERENCE_RUN = 47049443563
REFERENCE_COUNT = 17453
REFERENCE_SYMVERS = "b1d4cb0183a466fc18ace212ee380be2b889cc58f29b584329beaaafcb8564c9"
REFERENCE_CONFIG = "574d8d03716bb63946ae177fc0c33f9ddb39f4a28dc95b570acdb282e8cd301f"
REFERENCE_BACKEND = "e10c7fbed1c854fcc054626c88003195206ccea8"
PROFILES = {"control", "clang-r614150", "ccache-refresh", "zstd-160", "lz4-1111", "combined-r2"}
ECS_SHA = "4be18dd2caa0679363f46b6b8676ea4f5a881847"
BUILD_TOOLS_SHA = "434f141b6d22a773a163fa9c707b19b4d254d989"
COMPILER_ID = {"CONFIG_CC_VERSION_TEXT", "CONFIG_CLANG_VERSION", "CONFIG_AS_VERSION", "CONFIG_LLD_VERSION"}
REQUIRED_CONFIG = {"CONFIG_MODVERSIONS":"y", "CONFIG_VPNHIDE":"y",
                   "CONFIG_BPF_STREAM_PARSER":"n", "CONFIG_CFS_BANDWIDTH":"n",
                   "CONFIG_CGROUP_PIDS":"n", "CONFIG_LTO_CLANG_THIN":"y",
                   "CONFIG_AUTOFDO_CLANG":"y", "CONFIG_DEBUG_INFO_BTF":"y"}

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def symvers(p):
    rows = {}
    for line in p.read_text().splitlines():
        fields = line.split()
        if len(fields) not in (4,5) or not re.fullmatch(r"0x[0-9a-fA-F]{8}", fields[0]):
            raise ValueError(f"invalid symvers row: {line[:160]}")
        crc,name,provider,kind,*namespace = fields
        if name in rows or provider != "vmlinux":
            raise ValueError(f"duplicate/non-vmlinux export: {name}")
        rows[name] = [crc.lower(),provider,kind,*namespace]
    if not rows:
        raise ValueError("empty symvers")
    return rows

def config(p):
    rows = {}
    for line in p.read_text().splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            k,v=line.split("=",1)
        elif re.fullmatch(r"# CONFIG_[A-Za-z0-9_]+ is not set",line):
            k,v=line.split()[1],"n"
        else:
            continue
        if k in rows:
            raise ValueError(f"duplicate config: {k}")
        rows[k]=v
    if not rows:
        raise ValueError("empty config")
    return rows

def diff(a,b):
    return {k:[a.get(k),b.get(k)] for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}

def compare(old,new,oldcfg,newcfg,profile):
    changed=diff(old,new)
    cfg=diff(oldcfg,newcfg)
    allowed=COMPILER_ID if profile=="clang-r614150" else set()
    bad_cfg={k:v for k,v in cfg.items() if k not in allowed}
    required={k:[v,newcfg.get(k)] for k,v in REQUIRED_CONFIG.items() if newcfg.get(k)!=v}
    if newcfg.get("CONFIG_STREAM_PARSER") in ("m","y"):
        required["CONFIG_STREAM_PARSER"]=["disabled",newcfg.get("CONFIG_STREAM_PARSER")]
    return {"old_export_count":len(old),"new_export_count":len(new),
            "changed_exports":changed,"config_delta":cfg,"unapproved_config_delta":bad_cfg,
            "required_config_failures":required,
            "pass":not changed and not bad_cfg and not required}

def finish(output, report):
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("comparison","layout_delta")},indent=2))
    if "comparison" in report:
        c=report["comparison"]
        print("exports:",c["old_export_count"],c["new_export_count"],"changed",len(c["changed_exports"]),
              "unapproved config changes",len(c["unapproved_config_delta"]))
    return 0 if report["status"] in ("PASS","NO_CHANGE") else 1

def historical(ref,candidate,out,profile):
    assert profile in PROFILES
    if profile=="combined-r2":
        from combined_admission import historical as combined_historical
        return combined_historical(ref,candidate,out)
    a=ref/"kout/vmlinux.symvers"; c=ref/"kout/.config"
    checks={"reference_symvers_hash":digest(a)==REFERENCE_SYMVERS,
            "reference_config_hash":digest(c)==REFERENCE_CONFIG,
            "reference_backend":(ref/"vpnhide-backend-revision.txt").read_text().strip()==REFERENCE_BACKEND}
    old,new=symvers(a),symvers(candidate/"vmlinux.symvers")
    checks["reference_export_count"]=len(old)==REFERENCE_COUNT
    cmp=compare(old,new,config(c),config(candidate/".config"),profile)
    accepted=cmp["pass"]
    admission="STRICT_IDENTICAL"
    review_run=None
    if profile=="zstd-160":
        from zstd_reviewed_admission import read_review, linked_checks, consumer_checks, REVIEW_RUN
        review,audit=read_review()
        checks.update(linked_checks(review,old,new,cmp))
        checks.update(consumer_checks(review,audit))
        checks["review_candidate_exact_config_bytes"]=digest(candidate/".config")==review["candidate"]["evidence_files_sha256"]["effective.config"]
        accepted=all(checks.values())
        admission="REVIEWED_ZSTD_LINKED_DELTA_PENDING_PAIRED"
        review_run=REVIEW_RUN
    elif profile=="lz4-1111":
        from lz4_reviewed_admission import read_review, linked_checks, consumer_checks, recipe_checks, REVIEW_RUN
        review,audit=read_review()
        checks.update(linked_checks(review,old,new,cmp))
        checks.update(consumer_checks(review,audit))
        checks.update(recipe_checks(review))
        checks["lz4_review_candidate_exact_config_bytes"]=digest(candidate/".config")==review["candidate"]["evidence_files_sha256"]["effective.config"]
        accepted=all(checks.values())
        admission="REVIEWED_LZ4_LINKED_DELTA_PENDING_PAIRED"
        review_run=REVIEW_RUN
    return finish(out/"historical-report.json",{"status":"PASS" if all(checks.values()) and accepted else "FAIL",
          "reference_run":REFERENCE_RUN,"profile":profile,"reference_checks":checks,"comparison":cmp,
          "admission":admission,"strict_identical":cmp["pass"],
          "reviewed_consumer_snapshot_run":review_run,
          "module_imports_independently_rechecked":False,"boot_tested":False})

def unique_evidence(root,profile):
    hits=[p.parent for p in root.rglob("profile.txt") if p.read_text().strip()==profile]
    if len(hits)!=1:
        raise ValueError(f"expected exactly one evidence directory for {profile}; got {len(hits)}")
    return hits[0]

def paired(root,profile,out,reuse_lz4_control=False):
    assert profile in PROFILES-{"control"}
    if profile=="combined-r2":
        import os
        from combined_admission import paired as combined_paired
        if reuse_lz4_control:
            raise ValueError("combined profile uses its own explicit pinned control")
        return combined_paired(root,out,os.environ["GITHUB_SHA"],os.environ["GITHUB_REF_NAME"])
    a,b=unique_evidence(root,"control"),unique_evidence(root,profile)
    historical = {p.name: json.loads((p/"historical-report.json").read_text())["status"] for p in (a,b)}
    control_historical = json.loads((a/"historical-report.json").read_text())["status"]
    candidate_historical = json.loads((b/"historical-report.json").read_text())["status"]
    if control_historical != "PASS" or (profile not in {"zstd-160","lz4-1111"} and candidate_historical != "PASS"):
        raise ValueError(f"historical gate not passed: {historical}")
    checks={"control_historical_pass": control_historical=="PASS",
            "candidate_historical_pass": candidate_historical=="PASS"}
    control_reference={"mode":"FRESH_SAME_RUN","fresh_same_run":True}
    if reuse_lz4_control:
        if profile!="lz4-1111":
            raise ValueError("pinned LZ4 control can only be used for lz4-1111")
        from pinned_lz4_control import read_pin, verify_evidence, check_preflight, reference_record
        pin=read_pin()
        verify_evidence(a,pin)
        checks["pinned_control_preflight_pass"]=check_preflight(b,pin)
        control_reference=reference_record()
    source_delta = {}
    for path, kind in ((a, "control"), (b, profile)):
        uses_ecs = kind == "ccache-refresh"
        checks[f"{kind}_compiler_invocation"] = (
            (path/"compiler-invocation.txt").read_text().strip() ==
            ("/usr/local/bin/ccache clang" if uses_ecs else "clang"))
        checks[f"{kind}_ecs_identity"] = (
            (path/"ccache-source-revision.txt").read_text().strip() ==
            (ECS_SHA if uses_ecs else "NOT_USED"))
        checks[f"{kind}_build_tools_pin"] = (
            (path/"build-tools-revision.txt").read_text().strip() == BUILD_TOOLS_SHA)
    shared=["source-revisions.txt","source-files.sha256","source-top-level.sha256","afdo-sha256.txt","vpnhide-backend-revision.txt"]
    for file in shared:
        if profile == "zstd-160" and file == "source-files.sha256":
            from zstd_r2 import paired_source_checks
            extra, source_delta = paired_source_checks(a,b)
            checks.update(extra)
        elif profile == "lz4-1111" and file == "source-files.sha256":
            from lz4_r2 import paired_source_checks
            extra, source_delta = paired_source_checks(a,b)
            checks.update(extra)
        else:
            checks["identical_"+file]=digest(a/file)==digest(b/file)
    components={"clang":["clang-version.txt","clang-binaries.sha256"],
                "ccache":["ccache-binary.sha256","ccache-version.txt","ccache-source-revision.txt","compiler-invocation.txt"],
                "build-tools":["build-tools-revision.txt","build-tools-files.sha256"]}
    expected={"clang-r614150":"clang","ccache-refresh":"ccache","zstd-160":None,"lz4-1111":None}[profile]
    tool_deltas={group:[f for f in files if digest(a/f)!=digest(b/f)] for group,files in components.items()}
    for group in components:
        if group!=expected:
            checks["unchanged_"+group]=not tool_deltas[group]
    old,new=symvers(a/"vmlinux.symvers"),symvers(b/"vmlinux.symvers")
    cmp=compare(old,new,config(a/"effective.config"),config(b/"effective.config"),profile)
    la,lb=[json.loads((p/"btf-layouts.json").read_text()) for p in (a,b)]
    layouts=diff(la["layouts"],lb["layouts"])
    checks["selected_btf_present"]=not la["missing_required"] and not lb["missing_required"]
    checks["selected_btf_layouts_identical"]=not layouts
    checks["linked_exports_and_config"]=cmp["pass"]
    admission="STRICT_EQUALITY"
    review_run=None
    if profile == "zstd-160":
        zstd_required={"ZSTD_CCtx_s","ZSTD_CCtx_params_s","ZSTD_CDict_s","ZSTD_DCtx_s",
                       "ZSTD_DDict_s","ZSTD_MatchState_t","ZSTD_inBuffer_s","ZSTD_outBuffer_s","zstd_ctx"}
        checks["zstd_btf_coverage"] = zstd_required <= la["layouts"].keys() and zstd_required <= lb["layouts"].keys()
        obj_a,obj_b=[json.loads((p/"zstd-kmi/linked-report.json").read_text()) for p in (a,b)]
        checks["zstd_objects_match_linked"] = obj_a["status"]==obj_b["status"]=="PASS"
        # Only the version-specific reviewed result replaces the three strict
        # equality predicates; the original comparison remains in the report.
        from zstd_reviewed_admission import read_review, paired_checks, REVIEW_RUN
        review,audit=read_review()
        checks.pop("selected_btf_layouts_identical")
        checks.pop("linked_exports_and_config")
        checks.update(paired_checks(review,audit,a,b,old,new,cmp,la,lb,layouts,obj_a,obj_b))
        admission="REVIEWED_ZSTD_DELTA"
        review_run=REVIEW_RUN
        changed=bool(source_delta)
    elif profile == "lz4-1111":
        from lz4_r2 import LZ4_REQUIRED
        checks["lz4_btf_coverage"]=LZ4_REQUIRED<=la["layouts"].keys() and LZ4_REQUIRED<=lb["layouts"].keys()
        obj_a,obj_b=[json.loads((p/"lz4-kmi/linked-report.json").read_text()) for p in (a,b)]
        checks["lz4_objects_match_linked"]=obj_a["status"]==obj_b["status"]=="PASS" and len(obj_a["object_crc"])==len(obj_b["object_crc"])==19
        # Only the exact version-specific review replaces equality; no
        # blanket LZ4 prefix whitelist or global CRC/type relaxation.
        from lz4_reviewed_admission import read_review, paired_checks, REVIEW_RUN
        review,audit=read_review()
        checks.pop("selected_btf_layouts_identical")
        checks.pop("linked_exports_and_config")
        checks.update(paired_checks(review,audit,a,b,old,new,cmp,la,lb,layouts,obj_a,obj_b))
        admission="REVIEWED_LZ4_DELTA"
        review_run=REVIEW_RUN
        changed=bool(source_delta)
    else:
        changed=bool(tool_deltas[expected])
    status=("PASS" if changed else "NO_CHANGE") if all(checks.values()) else "FAIL"
    return finish(out,{"status":status,"profile":profile,"checks":checks,"tool_deltas":tool_deltas,
                       "layout_delta":layouts,"source_delta":source_delta,"comparison":cmp,
                       "strict_identical_exports_and_config":cmp["pass"],
                       "strict_identical_selected_btf":not layouts,
                       "admission":admission,
                       "reviewed_consumer_snapshot_run":review_run,
                       "boot_tested":False,"flash_authorized":False,
                       "control_reference":control_reference,
                       "scope":"full vmlinux export CRCs and metadata; selected BTF layouts; source/tool comparison; pinned control reuse is explicit; reviewed library exceptions are snapshot-bound, not proof of bootability"})

if __name__=="__main__":
    if sys.argv[1]=="historical":
        sys.exit(historical(*map(Path,sys.argv[2:5]),sys.argv[5]))
    elif sys.argv[1]=="paired":
        extra=sys.argv[5:]
        if extra not in ([],["--pinned-lz4"]):
            raise SystemExit("unknown paired control option")
        sys.exit(paired(Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]),bool(extra)))
    else:
        sys.exit("usage: historical REF OUT EVIDENCE PROFILE | paired ROOT PROFILE REPORT")
