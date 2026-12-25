#!/usr/bin/env python3
"""Replay R4.2a from Git receipts or from both original GitHub artifacts."""
from datetime import datetime
import io
import lzma
from pathlib import Path
import stat
import sys
import tempfile
from zipfile import ZipFile

import image_identity as ident
from image_identity import HERE, need, digest, entry
PREV = HERE.parent / "r42"
sys.path.insert(0, str(PREV))
import check_353 as prev
from check_353 import load, r42

RUN, JOB = 51773071529, 160054871222
HEAD = "3c2df7d7174dca1994181d131b12c29a80a13358"
TREE = "4b317c7a8cbf650f7d31e83c7e61f1f9d98b1329"
CI = "89c5bda853b01ffaf05156e72c1ee5ceb9578decfc09dec87a2d8317f650f264"
IDENTITY = "4996dd905f2a15687762d93a08d99f6a87c06dfcfd0563cd769b905ad20f186d"
WHO = r42.identity(HEAD, str(RUN), "1")
NAMES = dict(diag=f"dodge-6.6.164-r2-diagnostics-{RUN}",
             review=f"dodge-6.6.164-r42-review-{RUN}-1")
P = "production-evidence/"
CONFIG = "kout/.config"
BTF = "experiment-evidence/vmlinux.btf"
FIELDS = [
    ["include/generated/compile.h", "LINUX_COMPILE_BY", 6],
    ["include/generated/compile.h", "LINUX_COMPILE_HOST", 13],
    ["include/generated/compile.h", "LINUX_COMPILER", 325],
    ["init/utsversion-tmp.h", "UTS_VERSION", 14],
    ["include/generated/utsversion.h", "UTS_VERSION", 43],
]


def unpack_review(path, meta, dest):
    """No executables, symlinks, extra entries or paths. Accept exactly the two review files."""
    need(0 < meta["bytes"] < 100 << 20, "ZIP length")
    z = r42.boot.regular(path, meta["bytes"])
    need(digest(z) == meta["sha256"], "review ZIP SHA-256")
    with ZipFile(io.BytesIO(z)) as archive:
        files = archive.infolist()
        need(sorted(f.filename for f in files) == ["Image", "review.json"], "review names")
        need(all(f.filename == f.orig_filename and stat.S_ISREG(f.external_attr >> 16)
                 for f in files), "regular files")
        r42.boot.plan(archive.getinfo("Image").file_size)
        need(0 < archive.getinfo("review.json").file_size < 1 << 20, "report size")
        dest.mkdir(mode=0o700)
        entries = {}
        for f in files:
            raw = archive.read(f)
            need(len(raw) == f.file_size, "member length")
            entries[f.filename] = entry(raw)
            with (dest / f.filename).open("xb") as out:
                out.write(raw)
    return entries


def verify_meta(ci, ref):
    r, j, log = ci["run"], ci["job"], ci["log_extract"]
    need((r["repo"], r["branch"], r["head_sha"], r["head_tree"], r["workflow"], r["workflow_id"],
          r["number"], r["id"], r["attempt"], r["event"], j["id"]) ==
         (r42.REPO, r42.BRANCH, HEAD, TREE, r42.WORKFLOW, 359056441,
          354, RUN, 1, "workflow_dispatch", JOB), "dispatch identity")
    need(j["conclusion"] == r["conclusion"] == "failure", "CI status")
    outcomes = {s["number"]: s["conclusion"] for s in j["steps"]}
    need(len(outcomes) == len(j["steps"]) and all(outcomes.get(i) == "success"
         for i in [45, 46, 48, 49, 50, 51, 52]) and
         [i for i, status in outcomes.items() if status == "failure"] == [47], "steps")
    need(log["exit_codes"] == [1] and log["field_lengths"] == FIELDS, "exit status or fields")
    need(log["genkey"] is True and log["match_version_lines"] == dict(cc=True, ld=True, pahole=True),
         "build or tool log")
    need(all(log[k] == ref["log_extract"][k] for k in ("groups", "test_counts", "ok_no_skip",
         "offsets", "offsets_sha256", "failed_hunks", "fuzz", "fetch_head", "gate_error",
         "susfs_kallsyms_linked_pass", "afdo_and_thinlto_verified")), "CI checks")
    need(set(ci["artifacts"]) == set(NAMES), "artifact set")
    for kind, name in NAMES.items():
        meta = ci["artifacts"][kind]
        need(meta["name"] == name and dict(id=meta["id"], digest=True, url=True)
             in log["uploads_in_log"], "artifact receipt")
        ttl = datetime.fromisoformat(meta["expires_at"]) - datetime.fromisoformat(meta["created_at"])
        need(abs(ttl.total_seconds() - 14 * 86400) < 300, "retention window")


def controls(ci, report, fp):
    ref = load(PREV / "ci.json")
    need(r42.prod.digest(PREV / "ci.json") == prev.CI and r42.prod.digest(r42.R35 / "ci.json") == r42.INDEX,
         "previous archive indexes")
    verify_meta(ci, ref)
    contract = r42.prod.read_contract()
    oldcfg = r42.gate.BASE / "kernel.config"
    need(contract["config_transition"]["config_raw_sha256"] == r42.prod.digest(oldcfg)
         and contract["config_transition"]["config_canonical_sha256"] ==
         r42.prod.canonical(r42.prod.config(oldcfg)) and contract["symvers_raw_sha256"] ==
         digest(lzma.decompress((r42.gate.BASE / "vmlinux.symvers.xz").read_bytes())), "#343 vs RC2")
    idx, raw = (ci["artifacts"][k]["entries"] for k in ("diag", "review"))
    old = load(r42.R35 / "ci.json")["artifact"]["entries"]
    for num, table in [(352, old), (353, ref["artifacts"]["diag"]["entries"])]:
        change = prev.delta(table, idx)
        need(change == ci[f"comparison_{num}"] and change["added"] == [P+"r42-review.json"]
             and not change["removed"], "diagnostic inventory")
    need(all(idx[k] == old[k] for k in r42.FIXED) and
         report["evidence_sha256"] == {p: idx[p]["sha256"] for p in r42.BOUND}, "diagnostic bindings")
    for k in ("linked-report.json", "diagnostic-review.json", "trust-review.json"):
        need(idx[P+k] == entry((HERE / k).read_bytes()), k)
    need(set(raw) == {"Image", "review.json"} and
         idx[P+"r42-review.json"] == raw["review.json"] == entry((HERE / "review.json").read_bytes()),
         "report copies")
    linked, trust = load(HERE / "linked-report.json"), load(HERE / "trust-review.json")
    r42.strict(linked, load(HERE / "diagnostic-review.json"), WHO)
    need(report["identity"] == WHO and report["strict_failed"] == sorted(r42.diag.OLD | r42.diag.PAIR),
         "identity or strict failures")
    for obj in (ci, report):
        need(obj["status"] == "REVIEW_REQUIRED" and all(obj[k] is False for k in
             ("release_allowed", "boot_allowed", "boot_tested")), "scope")
    image = report["image"]
    need(report["packaged"] is False and raw["Image"] == dict(size=image["bytes"], sha256=image["sha256"])
         and linked["image_sha256"] == image["sha256"] == trust["image_sha256"] == fp["image_sha256"]
         and r42.boot.plan(image["bytes"]) == report["planned_layout"], "Image identity")
    bounds = fp["bounds"]
    data = bounds["sections"][".data"]
    need(bounds["file_bytes"] == image["bytes"] == data["offset"]+data["file_bytes"]
         and bounds["memory_bytes"] == image["memory_bytes"] == data["offset"]+data["memory_bytes"],
         "image bounds")
    need(report["config_sha256"] == idx[CONFIG]["sha256"] == idx[P+"embedded.config"]["sha256"]
         == idx["resolved-kernel.config"]["sha256"] and fp["ikconfig"]["raw"] == idx[CONFIG]
         and report["compiled_cmdline"] == load(r42.R35.parent / "preboot/cmdline.json")["cmdline"], "config")
    offsets = fp["compiled_cmdline_offsets"]
    need(set(offsets) == {".text", ".data"} and all(
         info["offset"] <= offsets[k] and offsets[k]+len(report["compiled_cmdline"].encode())+1
         <= info["offset"]+info["file_bytes"] for k, info in bounds["sections"].items()), "cmdline sections")
    need(report["zram_builtin"] is True and report["zram_writeback_compiled"] is False and
         all(report[k] is None for k in ("cmdline_runtime", "runtime_provider", "runtime_swap",
                                        "runtime_writeback")) and fp["runtime_confirmed"] is False,
         "runtime cannot be inferred")
    z = load(r42.R35 / "zram.json")
    need(z["config_sha256"] == idx[CONFIG]["sha256"] and z["btf"]["sha256"] == idx[BTF]["sha256"]
         and report["vermagic_suffix"] == "SMP preempt mod_unload modversions aarch64"
         and linked["reference_run"] == contract["reviewed_run"], "review profile")
    notes = fp["notes"]
    need(notes["btf"] == idx[BTF] and 0 <= notes["note_start"] == notes["btf_offset"]-84
         and notes["note_sequence"]["size"] == 84 and notes["gnu_note_offset"]+36 == notes["btf_offset"]
         and notes["gnu_note_offset"] in notes["gnu_candidates"] and len(bytes.fromhex(notes["gnu_build_id"])) == 20
         and any(bytes.fromhex(notes["gnu_build_id"]))
         and notes["btf_offset"]+idx[BTF]["size"] <= image["bytes"], "GNU note and BTF")
    need(fp["banners"]["field_lengths"] == [x[-1] for x in FIELDS] and
         fp["banners"]["array_sizes"] == [369, 409, 438], "banner sizes")
    cert, = trust["certificates"]
    need(fp["module_cert"] == dict(offset=trust["image_list_offset"], spki_sha256=cert["spki_sha256"],
         der=dict(size=cert["bytes"], sha256=cert["der_sha256"])), "independent DER")
    need(report["module_spki_sha256"] == cert["spki_sha256"] != r42.diag.STOCK_SPKI and
         trust["stock_spki_in_list"] is False and trust["stock_spki_sha256"] == r42.diag.STOCK_SPKI and
         all(trust[k] is None for k in ("keys_loaded", "rom_key_trusted", "module_acceptance")), "trust")


def replay(diag, raw, ci, report, fp):
    for name, folder in (("diag", diag), ("review", raw)):
        r42.replay.files(folder, ci["artifacts"][name]["entries"])
    need(r42.verify(diag, raw, WHO) == report, "full replay")
    image = r42.boot.regular(raw / "Image", report["image"]["bytes"])
    need(ident.fingerprint(image, diag, report) == fp, "independent Image checks")
    p = diag / P
    manifest = r42.replay.manifest(p / "prepared-files.jsonl.gz", load(p / "prepared-manifest.json"))
    need(all(manifest[k][1] == h for k, h in load(HERE / "sources.json").items()), "source identity")
    need("GENKEY  certs/signing_key.pem" in (diag / "tmp/kbuild.log").read_text()
         and load(p / "dependency-versions-final.json")["dynamic"]["bakasu"]["actual_driver_version_code"]
         == load(r42.R35 / "dependency-versions-final.json")["dynamic"]["bakasu"]["actual_driver_version_code"],
         "build log or dependency")
    print("OK ZIPs, Image, IKCONFIG, X.509, vermagic, GNU build ID, banners, BTF, ROM and KMI")


def main():
    need(r42.prod.digest(HERE / "ci.json") == CI and
         r42.prod.digest(HERE / "identity.json") == IDENTITY, "local receipt")
    ci, report, fp = (load(HERE / name) for name in ("ci.json", "review.json", "identity.json"))
    controls(ci, report, fp)
    print("OK Git receipts #354, attempt 1, five strict failures, REVIEW_REQUIRED")
    if len(sys.argv) == 1:
        return
    need(len(sys.argv) == 3, "expected diagnostics ZIP, then review ZIP")
    with tempfile.TemporaryDirectory() as work:
        for name, path, unpack in zip(("diag", "review"), sys.argv[1:], (prev.unpack, unpack_review)):
            meta = ci["artifacts"][name]
            need(unpack(Path(path), meta, Path(work) / name) == meta["entries"], name)
        replay(Path(work) / "diag", Path(work) / "review", ci, report, fp)


if __name__ == "__main__":
    main()
