#!/usr/bin/env python3
"""Replay the preserved decision, optionally starting from diagnostic ZIPs #352 and #353."""
from datetime import datetime
import io
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[5] / ".github/scripts"))
import btf353
import dodge_r42 as r42
from dodge_r42 import digest, load, need

HEAD = "05ad60f88f336417c36e0c9116c54d8184a979cf"
TREE = "42a0bc0c722c81515ec8c34dd13d572f3cf866c8"
RUN, JOB = 51764166431, 160026066220
WHO = r42.identity(HEAD, str(RUN), "1")
PREFIX = "home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/"
PROD = "production-evidence/"
ARTIFACTS = dict(diag=f"dodge-6.6.164-r2-diagnostics-{RUN}")
CI = "b1c347d09426e50f45d6ade117f004bef459dfa66bf1e7e1e8ead3658506928e"
ERROR = "changed vs #352: " + btf353.FILES[0]


def entry(raw):
    return dict(size=len(raw), sha256=digest(raw))


def unpack(path, meta, dest):
    """Only materialize regular files below a newly created private directory."""
    need(0 < meta["bytes"] < 100 << 20, "unexpected ZIP size")
    raw = r42.boot.regular(path, meta["bytes"])
    need(digest(raw) == meta["sha256"], "ZIP SHA-256")
    dest.mkdir(mode=0o700)
    entries = {}
    with ZipFile(io.BytesIO(raw)) as archive:
        files = archive.infolist()
        need(len(files) <= 128 and sum(f.file_size for f in files) <= 256 << 20, "ZIP bounds")
        for f in files:
            name = f.filename
            need(stat.S_ISREG(f.external_attr >> 16) and name == f.orig_filename, "regular ZIP member")
            need(name == "tmp/kbuild.log" or name.startswith(PREFIX), "diagnostic prefix")
            name = name.removeprefix(PREFIX)
            rel = PurePosixPath(name)
            need(name and name not in entries and str(rel) == name and not rel.is_absolute() and
                 ".." not in rel.parts and "\\" not in name, "unsafe or duplicate entry")
            data = archive.read(f)
            need(len(data) == f.file_size, "length")
            entries[name] = entry(data)
            target = dest / name
            need(dest.resolve() in target.resolve().parents, "target")
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                out.write(data)
    return entries


def delta(old, new):
    return dict(added=sorted(new.keys() - old.keys()), removed=sorted(old.keys() - new.keys()),
                changed=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]))


def verify_meta(ci, ref):
    run, job = ci["run"], ci["job"]
    need((run["repo"], run["branch"], run["head_sha"], run["head_tree"], run["workflow"],
          run["workflow_id"], run["number"], run["id"], run["attempt"], run["event"], job["id"]) ==
         (r42.REPO, r42.BRANCH, HEAD, TREE, r42.WORKFLOW, 359056441, 353, RUN, 1, "workflow_dispatch", JOB),
         "run identity")
    need(job["conclusion"] == run["conclusion"] == "failure", "CI status")
    steps = job["steps"]
    by_id = {s["number"]: s for s in steps}
    need(len(by_id) == len(steps) and [s["number"] for s in steps if s["conclusion"] == "failure"]
         == [47, 50] and all(by_id[i]["conclusion"] == "success" for i in [45, 46, 48, 49, 51])
         and by_id[52]["conclusion"] == "skipped",
         "step outcomes")
    log = ci["log_extract"]
    previous = ref["log_extract"]
    need(log["groups"] == previous["groups"][:8] + ["dodge_r42"] + previous["groups"][8:] and
         log["test_counts"] == previous["test_counts"][:8] + [13] + previous["test_counts"][8:] and
         log["ok_no_skip"] == len(log["groups"]), "CI tests")
    need(all(log[k] == previous[k] for k in ("offsets", "offsets_sha256", "failed_hunks", "fuzz",
         "fetch_head", "gate_error", "susfs_kallsyms_linked_pass", "afdo_and_thinlto_verified")),
         "log delta")
    need(log["exit_codes"] == [1, 1] and log["capture_error"] == "ValueError: " + ERROR
         and log["warnings"]["sha256"] == previous["warnings"]["sha256"], "post-link result")
    need(set(ci["artifacts"]) == set(ARTIFACTS), "archives")
    for kind, name in ARTIFACTS.items():
        meta = ci["artifacts"][kind]
        need(meta["name"] == name and dict(id=meta["id"], digest=True, url=True)
             in log["uploads_in_log"], "upload receipt")
        ttl = datetime.fromisoformat(meta["expires_at"]) - datetime.fromisoformat(meta["created_at"])
        need(abs(ttl.total_seconds() - 14 * 86400) < 300, "retention window")


def review(ci, zram):
    ref = load(r42.R35 / "ci.json")
    need(r42.prod.digest(r42.R35 / "ci.json") == r42.INDEX, "reference")
    verify_meta(ci, ref)
    idx = ci["artifacts"]["diag"]["entries"]
    old = ref["artifact"]["entries"]
    changes = delta(old, idx)
    need(changes == ci["comparison_352"] and len(idx) == len(old) == 90 and old.keys() == idx.keys()
         and [k for k in r42.FIXED if idx[k] != old[k]] == list(btf353.FILES), "diagnostics")
    for k in ("linked-report.json", "diagnostic-review.json", "trust-review.json"):
        need(idx[PROD + k] == entry((HERE / k).read_bytes()), k)
    linked, trust = load(HERE / "linked-report.json"), load(HERE / "trust-review.json")
    r42.strict(linked, load(HERE / "diagnostic-review.json"), WHO)
    need(ci["status"] == "REVIEW_REQUIRED" and all(ci[k] is False for k in
         ("release_allowed", "boot_allowed", "boot_tested", "raw_image_preserved")), "scope")
    need(linked["image_sha256"] == trust["image_sha256"] and idx[PROD + "image.sha256"] ==
         entry((linked["image_sha256"] + "  " + r42.prod.IMAGE + "\n").encode()), "Image reference")
    need(zram["config_sha256"] == idx["kout/.config"]["sha256"] == idx[PROD + "embedded.config"]["sha256"]
         == idx["resolved-kernel.config"]["sha256"], "configuration")
    btf = load(HERE / "btf353.json")
    before, after = btf["before"], btf["after"]
    need(before["sha256"] == old[btf353.FILES[0]]["sha256"] and
         after["sha256"] == idx[btf353.FILES[0]]["sha256"] == zram["btf"]["sha256"] and
         before["strings_sha256"] == after["strings_sha256"] and
         before["types"] == after["types"] == 164541 and
         before["incoming_references"] == after["incoming_references"] == 0, "BTF")
    prior = load(r42.R35 / "zram.json")
    need(prior["btf"]["sha256"] == before["sha256"] and
         zram == dict(prior, btf=dict(prior["btf"], sha256=after["sha256"])), "zRAM or runtime")
    refs = load(HERE / "split-refs.json")
    need(refs["count"] == 593 and not refs["direct_references"] and not refs["module_load_tested"]
         and refs["target_ids"] == [k for k, *_ in btf353.ROWS], "split references")
    model = load(HERE / "banner-probe.json")
    sizes = [trial["array_bytes"] for trial in model["model"]["trials"]]
    need([(r["id"], r["nelems_offset"], r["old"], r["new"]) for r in btf["arrays"]] == btf353.ROWS and
         sizes[0] == model["old"]["array_bytes"] == [r[2] for r in btf353.ROWS] and
         sizes[2] == [r[3] for r in btf353.ROWS] and model["model"]["actual_352_353_hostname_observed"]
         is False, "banner model")
    cert, = trust["certificates"]
    need(cert["spki_sha256"] != r42.diag.STOCK_SPKI and trust["stock_spki_in_list"] is False
         and trust["stock_spki_sha256"] == r42.diag.STOCK_SPKI and
         all(trust[k] is None for k in ("keys_loaded", "rom_key_trusted", "module_acceptance")), "trust")


def replay(old, new, ci):
    for d, meta in [(old, load(r42.R35 / "ci.json")["artifact"]), (new, ci["artifacts"]["diag"])]:
        r42.replay.files(d, meta["entries"])
    try:
        r42.profile(new, WHO)
    except ValueError as exc:
        need(str(exc) == ERROR, "unexpected rejection")
    else:
        raise ValueError("the original capture guard must reject #353")
    print("Reproduced:", ERROR)
    # Independent analyses only. Never change or substitute inputs to capture.
    need(btf353.compare(old, new) == load(HERE / "btf353.json"), "BTF delta")
    manifests = []
    for side in (old, new):
        p = side / PROD
        manifests.append(r42.replay.manifest(p / "prepared-files.jsonl.gz", load(p / "prepared-manifest.json")))
    need(manifests[0] == manifests[1] and len(manifests[1]) == 83367, "prepared paths")
    sources = load(HERE / "banner-sources.json")
    for group in (sources, load(HERE / "zram353.json")["source_sha256"], load(HERE / "zram/pages.json")["source_sha256"]):
        need(all(manifests[1][k][1] == v for k, v in group.items()), "sources")
    r42.replay.verify_link(new)
    actual = r42.zram_link.inspect((new / btf353.FILES[0]).read_bytes())
    need(actual == load(HERE / "zram353.json")["btf"], "zRAM types")
    print("OK ZIPs, 180 entries, prepared sources, KMI, BTF, zRAM. No raw Image.")


def main():
    need(r42.prod.digest(HERE / "ci.json") == CI, "index")
    ci = load(HERE / "ci.json")
    review(ci, load(HERE / "zram353.json"))
    print("OK #353 attempt 1, two failed steps, REVIEW_REQUIRED")
    if len(sys.argv) == 1:
        return
    need(len(sys.argv) == 3, "expected diagnostics ZIPs #352 and #353")
    with tempfile.TemporaryDirectory() as work:
        paths = [Path(work) / label for label in ("352", "353")]
        metas = [load(r42.R35 / "ci.json")["artifact"], ci["artifacts"]["diag"]]
        for folder, meta, path in zip(paths, metas, sys.argv[1:]):
            need(unpack(Path(path), meta, folder) == meta["entries"], folder.name)
        replay(*paths, ci)


if __name__ == "__main__":
    main()
