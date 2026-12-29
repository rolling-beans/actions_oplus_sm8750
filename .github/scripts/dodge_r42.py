#!/usr/bin/env python3
"""Bind a review-only raw Image to a specific dispatch. Never change the strict gate."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

import dodge_boot as boot
import dodge_gate as gate
import dodge_r33 as diag
import dodge_r417 as refresh
from dodge_boot import need, digest
from dodge_gate import load, prod

R35 = gate.DOC / "evidence/r3/r35"
sys.path.insert(0, str(R35))
import verify_artifacts as replay
import zram_link

REPO = "rolling-beans/actions_oplus_sm8750"
BRANCH = "migration/dodge-6.6.164-r2"
WORKFLOW = ".github/workflows/Build Kernel AOSP.yml"
INDEX = "fa599aa5cac796e7b52f7e9d5acdf8a90691f3bd934cae55d03e4f5040223241"
FIXED = """
kout/.config kout/vmlinux.symvers kout/modules.builtin kout/modules.builtin.modinfo
kout/include/config/kernel.release kout/include/generated/gki_module_protected_exports.h
kout/include/generated/gki_module_unprotected.h experiment-evidence/vmlinux.btf
experiment-evidence/btf-layouts.json production-evidence/config-delta.json
production-evidence/exports-delta.json production-evidence/btf-delta.json
production-evidence/series.json production-evidence/selection.json production-evidence/kmi-13.2.json
production-evidence/kmi-13.1.json production-evidence/module-review.json production-evidence/rom-review.json
production-evidence/first-requests.json production-evidence/zram-provider.json
""".split()
BOUND = FIXED + """
production-evidence/linked-report.json production-evidence/trust-review.json
production-evidence/diagnostic-review.json production-evidence/dependency-versions-final.json
production-evidence/prepared-manifest.json production-evidence/source-merge.json
production-evidence/preflight.json experiment-evidence/susfs-kallsyms-linked.json
""".split()


def identity(head, run, attempt):
    need(re.fullmatch("[0-9a-f]{40}", head) and
         all(re.fullmatch("[1-9][0-9]*", s) for s in (run, attempt)), "dispatch identity")
    return dict(repository=REPO, branch=BRANCH, workflow=WORKFLOW, head=head,
                run=run, attempt=attempt, event="workflow_dispatch")


def check_env(env):
    need(env["GITHUB_REPOSITORY"] == REPO and env["GITHUB_REF"] == "refs/heads/" + BRANCH
         and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
         and env["GITHUB_WORKFLOW_REF"] == REPO + "/" + WORKFLOW + "@refs/heads/" + BRANCH
         and env["DODGE_REVIEW_OUTPUT"] == "review-image", "not the R4.2 dispatch")
    return identity(env["GITHUB_SHA"], env["GITHUB_RUN_ID"], env["GITHUB_RUN_ATTEMPT"])


def strict(link, review, who):
    for item in (link, review):
        need(item["status"] == "REVIEW_REQUIRED" and item["release_allowed"] is False
             and item["boot_tested"] is False, "scope")
    checks = link["checks"]
    need(all(type(v) is bool for v in checks.values()) and
         checks == load(R35 / "linked-report.json")["checks"] and
         {k for k, v in checks.items() if not v} == diag.OLD | diag.PAIR, "strict delta")
    expected = load(R35 / "diagnostic-review.json")
    expected.update(head=who["head"], run=who["run"], image_sha256=link["image_sha256"])
    need(review == expected and not review["errors"] and
         all(v is True for v in review["diagnostic_checks"].values()), "post-link review")


def profile(root, who, *, r417=False):
    """Also usable on #352, which has diagnostics but no retrievable raw Image."""
    out = root / "production-evidence"
    need(prod.digest(R35 / "ci.json") == INDEX, "reference index")
    index = load(R35 / "ci.json")["artifact"]["entries"]
    hashes = {path: prod.digest(root / path) for path in BOUND + (refresh.EXTRA if r417 else [])}
    historical = {p: index[p]["sha256"] for p in FIXED}
    if r417:
        refresh.fixed(hashes, historical)
    else:
        for path in FIXED:
            need(hashes[path] == historical[path], "changed vs #352: " + path)
    link = load(out / "linked-report.json")
    validate = refresh.strict if r417 else strict
    validate(link, load(out / "diagnostic-review.json"), who)
    need(link["rom"] == load(out / "rom-review.json"), "ROM result")
    need((out / "image.sha256").read_text() == link["image_sha256"] + "  " + prod.IMAGE + "\n",
         "image.sha256")
    versions = load(out / "dependency-versions-final.json")
    if r417:
        refresh.dependencies(out, versions, who)
    else:
        ref = load(R35 / "dependency-versions-final.json")
        need(versions["workflow_commit"] == who["head"] and versions["dynamic"] == ref["dynamic"],
             "workflow or dependency revision")
    merge = load(out / "source-merge.json")
    need(merge["roots"] == gate.dodge_merge.ROOTS and merge["lts_tree"] == gate.dodge_merge.LTS_TREE
         and merge["source_tree"] == gate.dodge_merge.FINAL_TREE, "merged sources")
    prep = load(out / "prepared-manifest.json")
    expected = refresh.reference()["sources"]["after"] if r417 else load(R35 / "prepared-manifest.json")
    need(prep == expected, "prepared source drift")
    rows = replay.manifest(out / "prepared-files.jsonl.gz", prep)
    zram = load(R35 / "zram.json")
    cmd = load(R35.parent / "preboot/cmdline.json")
    for group in (zram["source_sha256"], cmd["inputs"]):
        need(all(rows[k][1] == v for k, v in group.items()), "zRAM or cmdline sources")
    expected_btf = refresh.zram_reference(zram["btf"]) if r417 else zram["btf"]
    need(zram_link.inspect((root / "experiment-evidence/vmlinux.btf").read_bytes()) == expected_btf,
         "zRAM BTF")
    kall = load(root / "experiment-evidence/susfs-kallsyms-linked.json")
    need(kall["linked_kallsyms"] == kall["system_map"] ==
         load(R35 / "susfs-kallsyms-linked.json")["system_map"], "linked kallsyms")
    replay.verify_link(root)
    return hashes


def certificate(image, report):
    start, size = report["image_list_offset"], report["list_size"]
    need(0 < start < start + size <= len(image) and size == report["module_region_size"]
         and report["source_sha256"] == diag.SOURCE and report["release_allowed"] is False
         and all(report[k] is None for k in ("keys_loaded", "rom_key_trusted", "module_acceptance")),
         "certificate bounds or trust claim")
    cert, = report["certificates"]
    block = image[start:start+size]
    need(0 < cert["bytes"] <= size and digest(block) == report["list_sha256"], "certificate list")
    result = diag.certs(block, size, block[:cert["bytes"]], b"")
    need(all(report[k] == v for k, v in result.items()) and not result["stock_spki_in_list"]
         and report["stock_spki_sha256"] == diag.STOCK_SPKI, "module key mismatch")
    return cert["spki_sha256"]


def inspect(root, path, who, *, r417=False):
    hashes = profile(root, who, r417=r417)
    out = root / "production-evidence"
    link, trust = (load(out / s) for s in ("linked-report.json", "trust-review.json"))
    layout = boot.plan(path.lstat().st_size)
    raw = boot.regular(path, layout["kernel_bytes"])
    info = boot.arm64(raw)
    need(info["sha256"] == link["image_sha256"] == trust["image_sha256"], "Image identity")
    config = prod.embedded_config(path)
    need(config == (root / "kout/.config").read_bytes() == (out / "embedded.config").read_bytes()
         == (root / "resolved-kernel.config").read_bytes(), "IKCONFIG bytes")
    zram_link.require_config(config.decode())
    fields = prod.config(root / "kout/.config")
    need(not gate.required_mismatches(fields), "profile mismatch")
    cmdline = json.loads(fields["CONFIG_CMDLINE"])
    need(cmdline == load(R35.parent / "preboot/cmdline.json")["cmdline"] and
         cmdline.encode() + b"\0" in raw, "compiled command line")
    release = (root / "kout/include/config/kernel.release").read_text().strip()
    suffix = gate.dodge_modules.vermagic(path, release)
    need(suffix == load(out / "module-review.json")["vermagic_suffix"], "vermagic")
    spki = certificate(raw, trust)
    report = dict(schema=1, identity=who, image=info, planned_layout=layout,
                kernel_release=release, vermagic_suffix=suffix, module_spki_sha256=spki,
                config_sha256=digest(config), compiled_cmdline=cmdline,
                cmdline_runtime=None, zram_builtin=True, zram_writeback_compiled=False,
                runtime_provider=None, runtime_writeback=None, runtime_swap=None,
                evidence_sha256=hashes, status="REVIEW_REQUIRED", boot_allowed=False,
                boot_tested=False, release_allowed=False, packaged=False,
                strict_failed=sorted(diag.OLD | diag.PAIR))
    if r417:
        btf = (root / "experiment-evidence/vmlinux.btf").read_bytes()
        need(digest(btf) == hashes["experiment-evidence/vmlinux.btf"] and raw.count(btf) == 1,
             "linked BTF not unique in Image")
        report.update(schema=2, profile="R4.17", comparison_sha256=refresh.REFERENCE,
                      strict_failed=sorted(k for k, ok in link["checks"].items() if not ok))
    return report


def capture(root, who, *, r417=False):
    """The failed strict step stays failed. Never upload an unchecked raw file."""
    path = root / prod.IMAGE
    report = inspect(root, path, who, r417=r417)
    target = root / "r42-review"
    target.mkdir()
    raw = boot.regular(path, report["image"]["bytes"])
    need(digest(raw) == report["image"]["sha256"], "Image changed before copy")
    with (target / "Image").open("xb") as f:
        f.write(raw)
    need(prod.digest(target / "Image") == report["image"]["sha256"], "review copy")
    prod.dump(target / "review.json", report)
    prod.dump(root / "production-evidence/r42-review.json", report)
    return report


def verify(root, folder, who, *, r417=False):
    need({p.name for p in folder.iterdir()} == {"Image", "review.json"} and
         not any(p.is_symlink() for p in folder.iterdir()), "unexpected review files")
    report = inspect(root, folder / "Image", who, r417=r417)
    need(report == load(folder / "review.json") == load(root / "production-evidence/r42-review.json"),
         "different review copies or run binding")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    modes.add_parser("review-r417").add_argument("workspace", type=Path)
    capture_parser = modes.add_parser("capture")
    capture_parser.add_argument("workspace", type=Path)
    capture_parser.add_argument("--r417", action="store_true")
    p = modes.add_parser("verify")
    p.add_argument("workspace", type=Path, help="extracted diagnostics")
    p.add_argument("folder", type=Path, help="extracted review artifact")
    p.add_argument("--r417", action="store_true")
    for key in ("head", "run", "attempt"):
        p.add_argument("--" + key, required=True)
    p.add_argument("--stock", type=Path, help="directory with #37 boot.img and clean init_boot.img")
    p.add_argument("--boot", type=Path, help="future boot file to compare, requires --stock")
    args = parser.parse_args()
    if args.action == "review-r417":
        who = check_env(os.environ)
        review = diag.collect(args.workspace)
        out = args.workspace / "production-evidence"
        refresh.strict(load(out / "linked-report.json"), review, who)
        refresh.dependencies(out, load(out / "dependency-versions-final.json"), who)
        print("R4.17 reviewed #355 delta only. Strict result remains REVIEW_REQUIRED.")
        return
    if args.action == "capture":
        result = capture(args.workspace, check_env(os.environ), r417=args.r417)
    else:
        if args.boot and not args.stock:
            parser.error("--boot needs --stock")
        result = verify(args.workspace, args.folder, identity(args.head, args.run, args.attempt),
                        r417=args.r417)
        if args.stock:
            raw = boot.regular(args.folder / "Image", result["image"]["bytes"])
            need(digest(raw) == result["image"]["sha256"], "Image changed")
            result["pair"] = boot.check_pair(args.stock, args.boot, raw)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
