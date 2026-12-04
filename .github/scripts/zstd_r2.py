#!/usr/bin/env python3
"""Stage a bounded, reproducible ZSTD 1.6.0 kernel-source experiment."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

CONTRACT = Path(__file__).with_name("zstd-r2-contract.json")
API = re.compile(rb"\b(?:zstd_compress_sequences_and_literals|ZSTD_compressSequencesAndLiterals)\b")


def in_scope(path):
    return (path.startswith("lib/zstd/") or
            bool(re.fullmatch(r"include/linux/zstd[^/]*\.h", path)) or
            path == "crypto/zstd.c")


def read_contract():
    c = json.loads(CONTRACT.read_text())
    for name in ("baseline", "candidate"):
        assert fingerprint(c[name]) == c[name + "_manifest_sha256"]
    assert len(c["baseline"]) == 61 and len(c["candidate"]) == 62
    assert set(c["candidate"]) - set(c["baseline"]) == {"lib/zstd/common/bmi2.h"}
    assert not set(c["baseline"]) - set(c["candidate"])
    assert c["candidate"]["crypto/zstd.c"] == c["baseline"]["crypto/zstd.c"]
    return c


def fingerprint(rows):
    return hashlib.sha256("".join(f"{rows[k]}  {k}\n" for k in sorted(rows)).encode()).hexdigest()


def inventory(root, crypto=True):
    paths = [p for p in (root/"lib/zstd").rglob("*")
             if p.is_file() and (p.suffix in (".c", ".h") or p.name == "Makefile")]
    paths += list((root/"include/linux").glob("zstd*.h"))
    if crypto:
        paths.append(root/"crypto/zstd.c")
    result = {}
    for p in paths:
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"not an ordinary source file: {p}")
        result[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def require(actual, expected, label):
    diff = {p: [expected.get(p), actual.get(p)]
            for p in sorted(actual.keys() | expected.keys())
            if expected.get(p) != actual.get(p)}
    if diff:
        raise ValueError(f"{label} source mismatch: {json.dumps(diff, sort_keys=True)}")


def candidate_only(c):
    return {p: v for p, v in c["candidate"].items() if p != "crypto/zstd.c"}


def prepare(kernel, generated, evidence):
    c = read_contract()
    require(inventory(kernel), c["baseline"], "historical ZSTD 1.5.7")
    require(inventory(generated, False), c["generated"], "official generated 1.6.0")
    mem = generated/"lib/zstd/common/mem.h"
    text = mem.read_text()
    assert text.count("#include <linux/unaligned.h>") == 1
    mem.write_text(text.replace("#include <linux/unaligned.h>", "#include <asm/unaligned.h>", 1))
    path = "lib/zstd/compress/zstd_opt.c"
    opt = generated/path
    anchor = '#include "zstd_compress_internal.h"\n'
    old = (kernel/path).read_text()
    i = old.index("/*\n * Disable inlining for the optimal parser")
    j = old.index(anchor, i)
    block = old[i:j]
    text = opt.read_text()
    assert "#define ZSTD_NO_INLINE 1" in block
    assert text.count(anchor) == 1 and "#define ZSTD_NO_INLINE" not in text
    opt.write_text(text.replace(anchor, block+anchor, 1))
    require(inventory(generated, False), candidate_only(c), "adapted generated")
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence/"zstd-preflight.json").write_text(json.dumps({
        "status": "SOURCE_PREPARED", "upstream_commit": c["zstd_commit"],
        "baseline_manifest_sha256": c["baseline_manifest_sha256"],
        "candidate_manifest_sha256": c["candidate_manifest_sha256"],
        "host_tests_passed": False, "applied": False}, indent=2)+"\n")
    print("ZSTD_SOURCE_PREFLIGHT_PASS")


def callers(kernel):
    found = []
    for directory, dirs, names in os.walk(kernel, followlinks=False):
        dirs[:] = [d for d in dirs if d not in (".git", ".hg", ".svn")
                   and (Path(directory)/d).relative_to(kernel).as_posix() != "lib/zstd"]
        for name in names:
            p = Path(directory)/name
            if p.suffix not in (".c", ".h") or p.is_symlink():
                continue
            rel = p.relative_to(kernel).as_posix()
            if rel.startswith("include/linux/zstd") and rel.endswith(".h"):
                continue
            data = p.read_bytes()
            for match in API.finditer(data):
                found.append({"file": rel, "line": data.count(b"\n", 0, match.start())+1,
                              "api": match.group().decode("ascii")})
    return sorted(found, key=lambda x: (x["file"], x["line"], x["api"]))


def apply(kernel, generated, evidence):
    c = read_contract()
    require(inventory(kernel), c["baseline"], "before apply")
    require(inventory(generated, False), candidate_only(c), "after tests")
    hits = callers(kernel)
    tests = (evidence/"zstd-host-tests.ok").read_text().strip() == c["zstd_commit"]
    report = {"status": "BLOCKED", "host_tests_passed": tests, "source_callers": hits,
              "upstream_commit": c["zstd_commit"], "binary_consumers_checked": False,
              "baseline_manifest_sha256": c["baseline_manifest_sha256"],
              "candidate_manifest_sha256": c["candidate_manifest_sha256"],
              "applied": False}
    dest = evidence/"zstd-port.json"
    dest.write_text(json.dumps(report, indent=2)+"\n")
    if hits or not tests:
        raise ValueError("unreviewed literal-buffer API source callers or missing host tests")
    for rel in sorted(candidate_only(c)):
        p = kernel/rel
        if p.is_symlink() or not p.parent.resolve().is_relative_to(kernel.resolve()):
            raise ValueError(f"unsafe target {rel}")
        if rel not in c["baseline"] and p.exists():
            raise ValueError(f"unexpected existing new file {rel}")
        if rel not in c["baseline"] or c["baseline"][rel] != c["candidate"][rel]:
            shutil.copyfile(generated/rel, p)
    require(inventory(kernel), c["candidate"], "after apply")
    report.update(status="APPLIED_FOR_RESEARCH", applied=True,
                  changed_paths=sorted(p for p in c["candidate"] if c["baseline"].get(p)!=c["candidate"][p]))
    dest.write_text(json.dumps(report, indent=2)+"\n")
    print("ZSTD_PORT_SOURCE_GATE_PASS", len(report["changed_paths"]))


def parse_source_manifest(p):
    rows = {}
    for line in p.read_text().splitlines():
        h, name = line.split("  ", 1)
        if name in rows or not re.fullmatch(r"[a-f0-9]{64}", h):
            raise ValueError("invalid source manifest")
        rows[name] = h
    if not rows:
        raise ValueError("empty source manifest")
    return rows


def paired_source_checks(a, b):
    c = read_contract()
    old, new = [parse_source_manifest(p/"source-files.sha256") for p in (a,b)]
    old_scope = {p:v for p,v in old.items() if in_scope(p)}
    new_scope = {p:v for p,v in new.items() if in_scope(p)}
    report = json.loads((b/"zstd-port.json").read_text())
    checks = {
        "zstd_control_exact_historical_source": old_scope == c["baseline"],
        "zstd_candidate_exact_reviewed_source": new_scope == c["candidate"],
        "all_other_captured_source_files_unchanged": (
            {p:v for p,v in old.items() if not in_scope(p)} ==
            {p:v for p,v in new.items() if not in_scope(p)}),
        "zstd_preflight_and_caller_gate": (
            report.get("status") == "APPLIED_FOR_RESEARCH" and
            report.get("upstream_commit") == c["zstd_commit"] and
            report.get("host_tests_passed") is True and report.get("applied") is True and
            report.get("source_callers") == [] and
            report.get("candidate_manifest_sha256") == c["candidate_manifest_sha256"]),
    }
    delta = {p: [old.get(p),new.get(p)] for p in sorted(old.keys() | new.keys()) if old.get(p)!=new.get(p)}
    return checks, delta


def linked(evidence, symvers):
    # The captured object-level CRCs must match the final linked providers.
    from dependency_kmi_gate import symvers as read_symvers
    final = read_symvers(symvers)
    observed = {}
    counts = {}
    expected = read_contract()["wrapper_exports"]
    for stem in ("zstd_common_module", "zstd_compress_module", "zstd_decompress_module"):
        path = evidence/f".{stem}.o.cmd"
        rows = re.findall(r"^#SYMVER\s+(\S+)\s+(0x[0-9a-fA-F]+)\s*$", path.read_text(), re.M)
        if sorted(name for name,crc in rows) != expected[stem] or not (evidence/f"{stem}.symtypes").stat().st_size:
            raise ValueError(f"missing or unexpected ZSTD object evidence: {stem}")
        counts[stem] = len(rows)
        for name, crc in rows:
            if name in observed:
                raise ValueError(f"duplicate object export: {name}")
            observed[name] = f"0x{int(crc,16):08x}"
    mismatches = {name:[crc,final.get(name,[None])[0]] for name,crc in observed.items()
                  if final.get(name,[None])[0] != crc}
    report = {"status":"PASS" if not mismatches else "FAIL",
              "object_export_counts":counts,"object_crc":observed,"linked_mismatches":mismatches}
    (evidence/"linked-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("ZSTD object vs final:",sum(counts.values()),"exports;",len(mismatches),"mismatches")
    return 0 if not mismatches else 1


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "linked":
        sys.exit(linked(*map(Path,sys.argv[2:4])))
    if action not in ("prepare", "apply"):
        sys.exit("usage: zstd_r2.py prepare|apply KERNEL GENERATED EVIDENCE | linked EVIDENCE SYMVERS")
    (prepare if action == "prepare" else apply)(*map(Path,sys.argv[2:5]))
