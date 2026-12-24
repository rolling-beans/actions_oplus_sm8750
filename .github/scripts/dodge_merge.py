#!/usr/bin/env python3
"""Materialize the reviewed Dodge R2 base, independently of moving branch tips."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import dodge_manifest

# a = ACK .164, b = common ACK .144, p = palazik, j = ASB base, s = December ASB
ROOTS = {
    "a": [
        "807d8c34a74fa74debabf4e5a72b950baddd3c9b",
        "cfe28057ba691d954572b5f04069103a73478c55"
    ],
    "b": [
        "712c2cd5cdc1c35470b3142e46622c0a8decc7c4",
        "75909b27513cc875807cf7e635f43a9cb1c2ca75"
    ],
    "p": [
        "7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b",
        "5c4f2472db5572125c25393e7c81bf70f87a6ec7"
    ],
    "s": [
        "1f0e3cc3aee75024821db84aff395f82d9d77195",
        "ea66ecbe79335542c64237035a1ee47c3d1cd27a"
    ],
    "j": [
        "79b0613b1469034890f89c55eca1f22691874e5b",
        "6f531ea8b30a025b4f22ccb2409ad6b52e005124"
    ]
}
CONFLICTS = """100644 eae4376c6859525c29f7a1004ded7099bc56ea8c 1	drivers/net/ethernet/intel/ice/ice_txrx.c
100644 4e110a008a257c9962b5fe127709c7552f4def38 2	drivers/net/ethernet/intel/ice/ice_txrx.c
100644 0139c393980aa55459c9d2c010896173082e2600 3	drivers/net/ethernet/intel/ice/ice_txrx.c
100644 c3ef93d71ff0f02819fe59717cadaa2d58d3cb5a 1	include/trace/hooks/mm.h
100755 fca0461e483619187d497ec2a5325afc1f781214 2	include/trace/hooks/mm.h
100644 f27118259b99a07271d6bcea256349a00f4bcbeb 3	include/trace/hooks/mm.h
100644 7284ca5e31712ad0c092f7de3c0e9da0b8e79720 1	kernel/sched/core.c
100755 ff50a571b95c44ba2d4fc576e8055876de4e85c3 2	kernel/sched/core.c
100644 6128f3057e29e27d36e4a81de2857b74c6b29b87 3	kernel/sched/core.c"""
ASB = """:100644 100644 c8934103989147f2e36e76a119d1c404e04fe4f0 c02cc5f68bcc8ed1e10ef80dd1e8cf8f494fe892 M	drivers/usb/gadget/android_configfs_uevent.c
:100644 100644 cadbd1a11922007ae75d401b2f0b320de86a153f 4e8e9b283e8e3a260d022e04f7dde32be9b6b597 M	drivers/usb/gadget/composite.c
:100644 100644 fae4036b5b34c36ea22058ff033ba857ae460b91 212def36dd1cd63fb3ad98c7dfdb874c6da6b2c0 M	drivers/usb/gadget/function/android_f_accessory.c
:100644 100644 384ec3d02b48f1503206b164253e958acb93603c 666fe8733a2a820b21d165f2d9677aed596e4d09 M	include/linux/usb/android_accessory.h"""
ICE = "drivers/net/ethernet/intel/ice/ice_txrx.c"
HOOK = "include/trace/hooks/mm.h"
SCHED = "kernel/sched/core.c"
USB = "drivers/usb/gadget/composite.c"
LTS_TREE = "a71fed0f85f0424280e772e7dc16b45d32410d39"
FINAL_TREE = "8f12f959881fee24561feb0be11efdb8a08f02ac"
PATH_DELTA = "7b13c23f9a8181eb46f176057a088b9ba7bad6848220c6fc4d585bc2e8d0acab"
SOURCES = {
    "p": ["https://github.com/palazik/android_kernel_common_oneplus_sm8750.git"],
    "abjs": ["https://android.googlesource.com/kernel/common",
             "https://github.com/crdroidandroid/android_kernel_oneplus_sm8750.git"],
}

def require(ok, what):
    if not ok:
        raise RuntimeError(what)


class Merger:
    def __init__(self, repo):
        self.repo = Path(repo).resolve()
        self.env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")
        for who in ("GIT_AUTHOR_", "GIT_COMMITTER_"):
            self.env[who + "NAME"] = "Dodge integration"
            self.env[who + "EMAIL"] = "dodge@example.invalid"
            self.env[who + "DATE"] = "2000-01-01T00:00:00Z"

    def git(self, *args, data=None, code=0):
        proc = subprocess.run(["git", "--git-dir=" + str(self.repo), "-c",
                               "merge.conflictStyle=merge", "-c", "merge.renames=true",
                               "-c", "core.autocrlf=false", *args],
                              env=self.env, stdout=subprocess.PIPE, input=data)
        if proc.returncode != code:
            print(proc.stdout[:2500].decode(errors="replace"), file=sys.stderr)
            raise subprocess.CalledProcessError(proc.returncode, args)
        return proc.stdout

    def oid(self, *args, **kwargs):
        result = self.git(*args, **kwargs).decode().strip()
        require(re.fullmatch("[0-9a-f]{40}", result), "Expected one SHA-1")
        return result

    def replace(self, tree, changes):
        # Rewrite just the ancestor directory entries. Preserve modes and all other OIDs.
        rows = self.git("ls-tree", "-z", tree).split(b"\0")[:-1]
        updated = []
        seen = set()
        for row in rows:
            meta, name = row.split(b"\t", 1)
            key = name.decode("utf-8", "surrogateescape")
            todo = {k: v for k, v in changes.items() if k.split("/", 1)[0] == key}
            if todo:
                seen.update(todo)
                mode, kind, oid = meta.decode().split()
                if kind == "blob":
                    require(set(todo) == {key}, "Invalid leaf")
                    mode, oid = todo[key]
                else:
                    require(kind == "tree", "Invalid directory")
                    oid = self.replace(oid, {k.split("/", 1)[1]: v for k, v in todo.items()})
                row = f"{mode} {kind} {oid}".encode() + b"\t" + name
            updated.append(row)
        require(seen == set(changes), "Resolution path missing")
        return self.oid("mktree", "-z", "--missing", data=b"\0".join(updated) + b"\0")

    def resolve(self, tree, path):
        data = self.git("show", tree + ":" + path)
        def fix(m):
            left, right = m.groups()
            if path == SCHED:
                require(left.endswith(b"\t\tif (cpuset_locked)\n") and
                        right == b"\t\tif (cpuset_locked) {\n", "cpuset context changed")
                return left.rsplit(b"\t\tif (", 1)[0] + right
            require(not left, "Unexpected hook conflict")
            return right.split(b"DECLARE_HOOK(android_vh_alloc_pages_reclaim_bypass,", 1)[0]
        data, n = re.subn(rb"^<<<<<<< [^\n]*\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]*\n",
                          fix, data, flags=re.M | re.S)
        require(n == 1 and not re.search(rb"^(<<<<<<<|=======|>>>>>>>)", data, re.M),
                "Invalid conflict count " + path)
        if path == HOOK:
            for name in (b"alloc_pages_reclaim_bypass", b"alloc_pages_failure_bypass",
                         b"workingset_memcg_refault_skip_account"):
                require(data.count(b"DECLARE_HOOK(android_vh_" + name + b",") == 1,
                        "Hook missing or duplicated")
        oid = self.oid("hash-object", "-w", "--stdin", data=data)
        if path == SCHED:
            require(oid == "02638a08064da4f7274101ac8a42310a1cce4668", "Wrong scheduler")
        return oid

    def integrate(self, refs):
        for k, (_, tree) in ROOTS.items():
            require(self.oid("rev-parse", refs[k] + "^{tree}") == tree, "Changed input " + k)
        out = self.git("merge-tree", "--write-tree", "--merge-base=" + refs["b"],
                       refs["p"], refs["a"], code=1).decode()
        raw, rest = out.split("\n", 1)
        require(rest.split("\n\n", 1)[0] == CONFLICTS, "Unreviewed conflict stages")
        require(self.oid("rev-parse", raw + ":" + USB) ==
                "e6608e5832045d5053c8922cff57464f0a0e4bc4", "Unexpected EP0 code")
        changes = {path: ("100755", self.resolve(raw, path)) for path in (SCHED, HOOK)}
        for path in (ICE, USB):
            changes[path] = ("100644", self.oid("rev-parse", refs["a"] + ":" + path))
        first = self.replace(raw, changes)
        require(first == LTS_TREE, "Unreviewed LTS tree " + first)
        parent = self.oid("commit-tree", first, "-p", refs["p"], "-p", refs["a"],
                          "-m", "Dodge: integrate ACK android15-6.6-lts .164")
        final = self.oid("merge-tree", "--write-tree", "--merge-base=" + refs["j"],
                         parent, refs["s"])
        diff = self.git("diff-tree", "--raw", "--no-commit-id", "--no-abbrev", "-r",
                        "--no-renames", first, final).decode().strip()
        require(diff == ASB, "Unexpected December ASB delta")
        require(final == FINAL_TREE, "Unreviewed ASB tree " + final)
        paths = self.git("diff-tree", "--name-status", "-r", "--no-renames", ROOTS["p"][1], final)
        require(hashlib.sha256(paths).hexdigest() == PATH_DELTA, "Unexpected palazik path delta")
        tip = self.oid("commit-tree", final, "-p", parent, "-p", refs["s"],
                       "-m", "Dodge: integrate ASB-2026-12-07_15-6.6")
        return dict(roots=ROOTS, resolutions=changes, lts_tree=first, source_tree=final,
                    path_delta_sha256=PATH_DELTA, changed_paths=len(paths.splitlines()),
                    lts_commit=parent, local_commit=tip, asb_delta=diff.splitlines())

    def fetch(self):
        receipts = {}
        for keys, sources in SOURCES.items():
            for url in sources:
                try:
                    self.git("fetch", "--no-tags", "--no-recurse-submodules", "--depth=1",
                             url, *(ROOTS[k][0] for k in keys))
                except subprocess.CalledProcessError:
                    if url == sources[-1]:
                        raise
                    continue
                receipts[keys] = url
                break
        return receipts


def main(workspace):
    src = workspace / "kernel_workspace" / "common"
    src.mkdir()
    with tempfile.TemporaryDirectory(dir=src.parent) as tmp:
        merger = Merger(tmp)
        merger.git("init", "--bare", "--object-format=sha1")
        origins = merger.fetch()
        result = merger.integrate({k: r[0] for k, r in ROOTS.items()})
        result["fetched_from"] = origins
        result["git"] = merger.git("version").decode().strip()
        merger.git("--work-tree=" + str(src), "read-tree", "--reset", "-u",
                   result["source_tree"])
    evidence = workspace / "production-evidence"
    evidence.mkdir(exist_ok=True)
    result["base_manifest"] = dodge_manifest.capture(src, evidence / "base-files.jsonl.gz")
    (evidence / "source-merge.json").write_text(json.dumps(result, indent=2) + "\n")
    (workspace / "kernel-source-revision.txt").write_text(result["local_commit"] + "\n")
    print("Reviewed pre-patch tree", result["source_tree"])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
