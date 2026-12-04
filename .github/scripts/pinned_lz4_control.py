#!/usr/bin/env python3
"""Reuse one verified LZ4 control, never implicitly replace or waive it."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PIN = HERE / "lz4-control-pin.json"
REPOSITORY = "rolling-beans/actions_oplus_sm8750"
WORKFLOW = ".github/workflows/Build Kernel AOSP.yml"
PREBUILD = "      - name: Preflight reused LZ4 control provenance\n"
BUILD = "      - name: 🔨 Build Kernel\n"

IDENTICAL_FILES = (
    "source-revisions.txt","source-top-level.sha256","afdo-sha256.txt",
    "vpnhide-backend-revision.txt","clang-version.txt","clang-binaries.sha256",
    "ccache-binary.sha256","ccache-version.txt","ccache-source-revision.txt",
    "compiler-invocation.txt","build-tools-revision.txt","build-tools-files.sha256",
)
PREFLIGHT_CHECKS = {
    "lz4_exact_sources_including_assembly",
    "only_four_reviewed_lz4_source_files_changed",
    "lz4_preflight_and_host_tests_passed",
} | {"identical_"+name for name in IDENTICAL_FILES}

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read_pin():
    p = json.loads(PIN.read_text())
    if (p["schema"], p["profile"], p["repository"]) != (1, "lz4-1111", REPOSITORY):
        raise ValueError("unexpected control pin identity")
    return p

def raw_recipe_fingerprint(text):
    # Exclude orchestration additions, not the original build recipe.
    # The explicitly isolated preflight step must be before Build Kernel.
    if PREBUILD in text:
        if text.count(PREBUILD) != 1 or text.count(BUILD) != 1:
            raise ValueError("ambiguous reuse preflight/build step")
        start = text.index(PREBUILD)
        end = text.index(BUILD, start)
        text = text[:start] + text[end:]
    def between(start, end):
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError("ambiguous build recipe anchors")
        i = text.index(start)
        j = text.index(end, i)
        return text[i:j]
    parts = [
        between("\nenv:\n", "\non:\n"),
        between("    env:\n      EXP_PROFILE:", "    steps:\n      - name: Checkout experiment helpers\n"),
        between("      - name: 🧠 Add swap space (for LTO link)\n",
                "      - name: Preserve experiment evidence\n"),
    ]
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()

def recipe_fingerprint(text):
    from combined_recipe import legacy_text
    from vpnhide310_transition import legacy_vpnhide_step
    return raw_recipe_fingerprint(legacy_text(legacy_vpnhide_step(text)))

def verify_checkout(repo, pin):
    if recipe_fingerprint((repo / WORKFLOW).read_text()) != pin["build_recipe_sha256"]:
        raise ValueError("pinned control build recipe drift; run with fresh control")
    from vpnhide310_transition import NEW_STEP, OLD_PATCH_TREE, NEW_PATCH_TREE
    migrated = NEW_STEP in (repo / WORKFLOW).read_text()
    for path, expected in pin["control_input_git_objects"].items():
        if migrated and path == "patches":
            if expected != OLD_PATCH_TREE:
                raise ValueError("unexpected historical patches pin")
            expected = NEW_PATCH_TREE
        actual = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD:" + path], text=True
        ).strip()
        if actual != expected:
            raise ValueError("pinned control input changed: " + path)

def verify_metadata(pin, artifact, job):
    run = artifact.get("workflow_run") or {}
    if not (
        artifact.get("id") == pin["artifact_id"]
        and artifact.get("name") == pin["artifact_name"]
        and artifact.get("expired") is False
        and artifact.get("digest") == "sha256:" + pin["archive_sha256"]
        and run.get("id") == pin["run_id"]
        and run.get("head_sha") == pin["head_sha"]
        and run.get("head_branch") == pin["branch"]
        and run.get("repository_id") == pin["repository_id"]
        and run.get("head_repository_id") == pin["repository_id"]
        and job.get("id") == pin["job_id"]
        and job.get("run_id") == pin["run_id"]
        and job.get("head_sha") == pin["head_sha"]
        and job.get("name") == "build (control)"
        and job.get("status") == "completed"
        and job.get("conclusion") == "success"
    ):
        raise ValueError("pinned control missing, expired, wrong origin, or unsuccessful")
    steps = {s["name"]: s["conclusion"] for s in job.get("steps", [])}
    if not all(steps.get(s) == "success" for s in pin["required_job_steps"]):
        raise ValueError("pinned control required step was not successful")

def verify_evidence(root, pin):
    rows = {}
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("symlink in pinned control evidence")
        if p.is_file():
            rows[p.relative_to(root).as_posix()] = sha(p)
    if rows != pin["evidence_sha256"]:
        raise ValueError("pinned control evidence does not match exact file hashes")
    if (root/"profile.txt").read_text().strip() != "control":
        raise ValueError("not a control profile")
    if json.loads((root/"historical-report.json").read_text())["status"] != "PASS":
        raise ValueError("historical control failed")
    obj=json.loads((root/"lz4-kmi/linked-report.json").read_text())
    if obj["status"] != "PASS" or obj["linked_mismatches"] or len(obj["object_crc"]) != 19:
        raise ValueError("pinned control object CRC evidence failed")
    from lz4_r2 import LZ4_REQUIRED
    layout=json.loads((root/"btf-layouts.json").read_text())
    if layout["missing_required"] or not LZ4_REQUIRED <= layout["layouts"].keys():
        raise ValueError("pinned control LZ4 BTF coverage is incomplete")

def extract_verified(archive, destination, pin):
    if sha(archive) != pin["archive_sha256"]:
        raise ValueError("pinned control ZIP digest mismatch")
    if destination.exists():
        raise ValueError("pinned control destination already exists")
    destination.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(set(names)) != len(names):
            raise ValueError("duplicate archive member")
        profiles=[n for n in names if n.endswith("/experiment-evidence/profile.txt") or n=="experiment-evidence/profile.txt"]
        if len(profiles)!=1:
            raise ValueError("ambiguous control archive evidence prefix")
        prefix=profiles[0][:-len("profile.txt")]
        entries={}
        for info in z.infolist():
            if not info.filename.startswith(prefix) or info.is_dir():
                continue
            name=info.filename[len(prefix):]
            path=PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or stat.S_ISLNK(info.external_attr>>16):
                raise ValueError("unsafe pinned control member")
            if info.file_size > 32*1024*1024 or name in entries:
                raise ValueError("oversized or duplicate control member")
            entries[name]=info
        if set(entries)!=set(pin["evidence_sha256"]):
            raise ValueError("unexpected or incomplete evidence inventory")
        for name,info in entries.items():
            dest=destination/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as inp,dest.open("xb") as out:
                shutil.copyfileobj(inp,out,1024*1024)
    verify_evidence(destination,pin)

def fetch(repo, destination):
    pin=read_pin()
    verify_checkout(repo,pin)
    def api(path):
        return json.loads(subprocess.check_output(["gh","api",path],text=True,timeout=60))
    artifact=api(f"repos/{REPOSITORY}/actions/artifacts/{pin['artifact_id']}")
    job=api(f"repos/{REPOSITORY}/actions/jobs/{pin['job_id']}")
    verify_metadata(pin,artifact,job)
    with tempfile.TemporaryDirectory(prefix="pinned-lz4-control-",dir=destination.parent) as tmp:
        archive=Path(tmp)/"control.zip"
        with archive.open("wb") as out:
            subprocess.run(["gh","api",f"repos/{REPOSITORY}/actions/artifacts/{pin['artifact_id']}/zip"],
                           stdout=out,check=True,timeout=120)
        extract_verified(archive,destination,pin)
    print("PINNED_LZ4_CONTROL_VERIFIED",pin["run_id"],pin["artifact_id"])

def preflight(control,candidate):
    pin=read_pin()
    verify_evidence(control,pin)
    from lz4_r2 import paired_source_checks
    checks,_=paired_source_checks(control,candidate)
    for name in IDENTICAL_FILES:
        checks["identical_"+name]=sha(control/name)==sha(candidate/name)
    if set(checks)!=PREFLIGHT_CHECKS:
        raise ValueError("unexpected source preflight schema")
    report={"status":"PASS" if all(checks.values()) else "FAIL",
            "control_run":pin["run_id"],"control_artifact":pin["artifact_id"],
            "control_archive_sha256":pin["archive_sha256"],"checks":checks}
    (candidate/"pinned-control-preflight.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    if report["status"]!="PASS":
        raise ValueError("pinned control provenance mismatch: "+str([k for k,v in checks.items() if not v]))
    print("PINNED_LZ4_CONTROL_PREFLIGHT_PASS",len(checks))

def reference_record():
    p=read_pin()
    return {"mode":"PINNED_CONTROL","run_id":p["run_id"],"job_id":p["job_id"],
            "artifact_id":p["artifact_id"],"archive_sha256":p["archive_sha256"],
            "head_sha":p["head_sha"],"fresh_same_run":False}

def check_preflight(candidate,pin):
    r=json.loads((candidate/"pinned-control-preflight.json").read_text())
    return (r["status"]=="PASS" and r["control_run"]==pin["run_id"]
            and r["control_artifact"]==pin["artifact_id"]
            and r["control_archive_sha256"]==pin["archive_sha256"]
            and set(r["checks"])==PREFLIGHT_CHECKS and all(v is True for v in r["checks"].values()))

if __name__=="__main__":
    action,*args=sys.argv[1:]
    if action=="fetch":
        fetch(*map(Path,args))
    elif action=="preflight":
        preflight(*map(Path,args))
    else:
        raise SystemExit("usage: pinned_lz4_control.py fetch REPO DEST | preflight CONTROL CANDIDATE")
