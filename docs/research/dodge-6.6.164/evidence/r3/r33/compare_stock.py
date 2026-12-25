#!/usr/bin/env python3
"""Compare the pinned crDroid source tree and #37 IKCONFIG to a diagnostic artifact."""
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

DOC = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DOC.parents[2] / ".github/scripts"))
import dependency_kmi_gate as kmi
import dodge_modules as dm

ROOT = "1ac11440f77800fd22637074e0b6d661ad97a60e"
DEFINITION = re.compile(r"^obj-\$\(CONFIG_([A-Za-z0-9_]+)\)\s*[:+]?=\s*([^#]+)")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_git(repo):
    """Use raw blobs including symlinks. No checkout filters or make execution."""
    cmd = ["git", "-C", repo]
    lines = sp.check_output(cmd + ["ls-tree", "-r", "-z", ROOT]).decode().split("\0")
    entries = []
    for line in lines[:-1]:
        fields, path = line.split("\t", 1)
        mode, kind, oid = fields.split()
        if kind != "blob":
            raise ValueError(path)
        entries.append((mode, oid, path))
    with tempfile.TemporaryFile() as batch:
        for _, oid, _ in entries:
            batch.write((oid + "\n").encode())
        batch.seek(0)
        with sp.Popen(cmd + ["cat-file", "--batch"], stdin=batch, stdout=sp.PIPE) as p:
            for mode, oid, path in entries:
                header = p.stdout.readline().decode().split()
                if len(header) != 3:
                    raise ValueError((path, oid, header))
                h, kind, size = header
                data = p.stdout.read(int(size))
                blob = hashlib.sha1(b"blob " + size.encode() + b"\0" + data).hexdigest()
                if h != oid or blob != h or kind != "blob" or p.stdout.read(1) != b"\n":
                    raise ValueError(path)
                yield path, mode, data
            if p.wait():
                raise RuntimeError("cat-file")


def manifest(path):
    with gzip.open(path) as f:
        rows = [json.loads(line) for line in f]
    out = {p: (mode, h) for mode, h, p in rows}
    if len(rows) != len(out):
        raise ValueError(path)
    return out


def compare(src, dst):
    common = src.keys() & dst.keys()
    return dict(same=sum(src[p] == dst[p] for p in common),
                mode_only=sum(src[p][1] == dst[p][1] and src[p][0] != dst[p][0] for p in common),
                changed=sum(src[p][1] != dst[p][1] for p in common),
                stock_only=len(src) - len(common), candidate_only=len(dst) - len(common))


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n")


def main(repo, art, dest):
    dest.mkdir(exist_ok=True)
    evidence = art / "production-evidence"
    prepared = manifest(evidence / "prepared-files.jsonl.gz")
    base = manifest(evidence / "base-files.jsonl.gz")
    stock = kmi.config(DOC / "evidence/abi/stock.config")
    candidate = kmi.config(art / "kout/.config")
    if kmi.config(evidence / "embedded.config") != candidate:
        raise ValueError("IKCONFIG")
    dlkm = dm.rows("dlkm")
    names = {dm.norm(n): n for n in dlkm}
    builtins = {dm.norm(Path(s).name) for s in (art / "kout/modules.builtin").read_text().splitlines()}
    source, objects = {}, defaultdict(set)
    mentions = defaultdict(set)
    flags = {k for k, x in stock.items() if x not in ("m", "n") and x != candidate.get(k)}
    tokens = re.compile(rb"\bCONFIG_[0-9A-Za-z_]+\b")
    for path, mode, data in read_git(repo):
        source[path] = mode, sha(data)
        if path.endswith((".c", ".S", ".h")) and b"CONFIG_" in data:
            for key in {s.decode() for s in tokens.findall(data)} & flags:
                mentions[key].add(path)
        if Path(path).name not in ("Kbuild", "Makefile"):
            continue
        for line in data.decode(errors="replace").replace("\\\n", " ").splitlines():
            match = DEFINITION.match(line.strip())
            if not match:
                continue
            key, rhs = match.groups()
            for word in rhs.split():
                if re.fullmatch(r"[-a-zA-Z0-9_./]+\.o", word):
                    objects["CONFIG_" + key].add(dm.norm(Path(word).stem))
    with (dest / "stock-delta.tsv").open("w") as f:
        print("change", "path", sep="\t", file=f)
        for key, row in sorted(source.items()):
            if prepared.get(key) != row:
                label = ("stock-only" if key not in prepared else
                         "mode" if row[1] == prepared[key][1] else "content")
                print(label, key, sep="\t", file=f)
    write(dest / "source-uses.json", {k: sorted(mentions[k]) for k in sorted(flags)})
    selected = {}
    for series in ("mc", "el"):
        for row in csv.DictReader((DOC / ("evidence/git/" + series + "-tree.tsv")).open(), delimiter="\t"):
            selected[row["path"]] = series
    for p in ("drivers/thermal/thermal_core.c", "drivers/thermal/thermal_core.h", "drivers/thermal/thermal_trip.c",
              "drivers/thermal/gov_step_wise.c", "include/linux/thermal.h", "drivers/md/dm.c",
              "kernel/bpf/btf.c", "kernel/power/wakelock.c", "drivers/ufs/host/ufs-qcom.c",
              "drivers/ufs/core/ufshcd.c", "drivers/block/zram/zram_drv.c", "mm/zsmalloc.c",
              "drivers/usb/host/xhci-sideband.c", "drivers/usb/host/Makefile", "include/linux/tcp.h",
              "include/net/tcp.h", "include/linux/sched.h", "include/uapi/linux/inet_diag.h",
              "certs/Makefile", "certs/system_keyring.c", "crypto/asymmetric_keys/pkcs7_trust.c",
              "kernel/module/gki_module.c", "kernel/module/version.c", "include/linux/kallsyms.h",
              "kernel/module/signing.c", "kernel/module/main.c", "crypto/asymmetric_keys/x509_loader.c",
              "drivers/usb/host/xhci.c", "drivers/usb/host/xhci.h", "drivers/tty/tty_port.c"):
        selected[p] = "scope"
    tracked = {p: [kind, source[p][1], prepared[p][1], source[p] == prepared[p]] for p, kind in selected.items()}
    enabled = Counter()
    with (dest / "config.tsv").open("w") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        out.writerow(["name", "stock", "candidate", "direct_obj", "matching_ko"])
        for key, x in sorted(stock.items()):
            if x == "n":
                continue
            y = candidate.get(key, "-")
            enabled[(x if x in ("y", "m") else "value") + ("_same" if x == y else "_different")] += 1
            # Include unchanged m as well, to account for every stock module setting.
            if x == y and x != "m":
                continue
            objs = objects[key]
            hits = [names[n] for n in sorted(objs & names.keys())]
            out.writerow([key, x, y, ",".join(sorted(objs)) or "-", ",".join(hits) or "-"])
    result = dict(stock_tree=ROOT, source_rows=len(source), base_rows=len(base), prepared_rows=len(prepared),
                  base=compare(source, base), prepared=compare(source, prepared), tracked=tracked,
                  enabled=enabled, builtin_module_name_overlap=sorted(builtins & names.keys()),
                  builtin_names=len(builtins), dlkm_names=len(dlkm),
                  inputs={s: sha((evidence / s).read_bytes()) for s in ("base-files.jsonl.gz",
                          "prepared-files.jsonl.gz", "embedded.config")},
                  stock_config=sha((DOC / "evidence/abi/stock.config").read_bytes()))
    write(dest / "source.json", result)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
