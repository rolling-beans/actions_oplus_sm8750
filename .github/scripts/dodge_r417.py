"""R4.17 review-only profile derived from #355. Does not grant release or boot."""
import json
import re

import dodge_gate as gate
from dodge_boot import digest, need
from dodge_gate import load, prod

R35 = gate.DOC / "evidence/r3/r35"
R416 = gate.DOC / "evidence/r4/r416"
REFERENCE = "d320dd5dddc4000bdb4793424c841ef43917b5546cb59060723b06842ffc0bc5"
BTF_REFERENCE = "de3e7ece04c6b5fdbd9ff48bb439c43a7813a9120abc34ec2b1789fcf6dc9e3a"
# Canonical [dynamic, kbuild_version_lines] from the verified #355 diagnostics ZIP.
VERSIONS = "c9bf5c098dc9cfcd6d85dffd177c4420b56fe8b6e7eb55cafad3d3e71c249d8f"
CHANGED = {"kout/modules.builtin.modinfo", "experiment-evidence/vmlinux.btf",
           "experiment-evidence/btf-layouts.json"}
EXTRA = ["production-evidence/" + file for file in (
    "prepared-files.jsonl.gz", "dodge-refresh.json", "dependency-versions.json",
    "dynamic-resolved.json", "susfs-context.json", "image.sha256")]


def reference():
    file = R416 / "comparison.json"
    need(prod.digest(file) == REFERENCE, "R4.16 comparison changed")
    return load(file)


def strict(link, review, who):
    """Preserve R3.3's negative result. Admit only the exact, reviewed #355 delta."""
    ref = reference()
    need(who["attempt"] == "1", "R4.17 first attempt only")
    need(link["status"] == "REVIEW_REQUIRED" and link["release_allowed"] is False
         and link["boot_tested"] is False, "scope")
    checks = load(R35 / "linked-report.json")["checks"]
    need(checks["bakasu_343"] is True, "old driver check")
    checks["bakasu_343"] = False
    need(prod.canonical(link["checks"]) == prod.canonical(checks), "strict delta")
    need(re.fullmatch(r"[a-f0-9]{64}", link["image_sha256"]) and
         (review["head"], review["run"], review["image_sha256"]) ==
         (who["head"], who["run"], link["image_sha256"]), "review identity")
    # Compare every other field, including errors, changed checks and negative flags.
    normalized = dict(review, head=ref["workflow_commit"], run="52445659281",
                      image_sha256=ref["link"]["compiled_image_sha256"])
    data = (json.dumps(normalized, sort_keys=True, indent=2) + "\n").encode()
    need(digest(data) == ref["extra_hashes"]["production-evidence/diagnostic-review.json"],
         "post-link review differs from #355")


def fixed(hashes, historical):
    ref = reference()["extra_hashes"]
    need({k for k in historical if historical[k] != ref[k]} == CHANGED, "reference scope")
    for path in historical:
        need(hashes[path] == ref[path], "changed vs #355: " + path)
    for name in ("prepared-manifest.json", "prepared-files.jsonl.gz", "susfs-context.json"):
        key = "production-evidence/" + name
        need(hashes[key] == ref[key], "changed vs #355: " + key)


def dependencies(out, versions, who):
    ref = reference()
    spec = gate.snapshot()
    need(versions["workflow_commit"] == who["head"], "workflow revision")
    gate.check_snapshot(spec, versions["dynamic"], linked=True)
    need(prod.canonical([versions["dynamic"], versions["kbuild_version_lines"]]) == VERSIONS,
         "dependency metadata or Kbuild drift")
    need(prod.digest(out / "dodge-refresh.json") == ref["refresh_sha256"]["sorted_receipt"]
         and load(out / "dodge-refresh.json") == spec, "refresh receipt")
    before = load(out / "dependency-versions.json")
    dynamic = before["dynamic"]
    gate.check_snapshot(spec, dynamic)
    need("actual_driver_version_code" not in dynamic["bakasu"], "unexpected pre-link driver")
    dynamic["bakasu"]["actual_driver_version_code"] = spec["bakasu_driver"]
    need(all(prod.canonical(v) == prod.canonical(versions[k]) for k, v in before.items())
         and before.keys() == {"schema", "workflow_commit", "dynamic", "fixed", "reference_comparison"},
         "pre-link and final dependencies")
    pre = load(out / "preflight.json")
    old = load(R35 / "preflight.json")
    need(set(pre["identity"]) == set(old["identity"]) | {"dodge-refresh.json"} and
         prod.canonical(dict(pre, identity={})) == prod.canonical(dict(old, identity={})),
         "preflight scope")
    # verify_link re-hashes all preflight inputs. Compare stable tool/source fields
    # separately because the ccache banner and binary include the workflow revision.
    original = load(R35 / "dependency-versions-final.json")["fixed"]
    actual = versions["fixed"]
    need(original.keys() == actual.keys(), "fixed inventory")
    for name in original:
        for key in ("commit", "tree", "prebuilts_commit", "binaries", "revision"):
            need(original[name].get(key) == actual[name].get(key), "fixed input: " + name)


def zram_reference(old):
    path = R416 / "btf.json"
    need(prod.digest(path) == BTF_REFERENCE, "R4.16 BTF evidence changed")
    extra = load(path)["additional_checks"]
    expected = dict(old, sha256=reference()["btf"]["after"], layouts={})
    for name, row in old["layouts"].items():
        item = extra[name]
        need(row["bytes"] == item["bytes"] and row["id"] == item["id_354"], "old zRAM BTF")
        expected["layouts"][name] = dict(row, id=item["id_355"])
    return expected
