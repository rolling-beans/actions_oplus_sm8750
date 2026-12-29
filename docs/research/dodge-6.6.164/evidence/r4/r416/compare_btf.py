#!/usr/bin/env python3
"""Read only the two identified diagnostics ZIPs. Compare BTF, not release eligibility."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / ".github/scripts/dependency_btf_layout.py").is_file())
sys.path.insert(0, str(REPO / ".github/scripts"))
from dependency_btf_layout import BTF, shape, snapshot
from lz4_r2 import LZ4_REQUIRED


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def read(path, expected):
    with open(path, "rb") as stream:
        require(hashlib.sha256(stream.read()).hexdigest() == expected, "wrong diagnostics ZIP")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            require(archive.testzip() is None, "ZIP CRC")
            def member(name):
                target, = [k for k in archive.namelist() if k.endswith("/experiment-evidence/" + name)]
                return archive.read(target)
            raw = member("vmlinux.btf")
            require(snapshot(raw, LZ4_REQUIRED) == json.loads(member("btf-layouts.json")), "CI layouts")
    parsed = BTF(raw)
    by_name = {}
    for idx, record in enumerate(parsed.types):
        if not record or record["kind"] not in (4, 5) or not record["name"]:
            continue
        key = ("struct " if record["kind"] == 4 else "union ") + record["name"]
        data = (digest(shape(parsed, idx)), idx, record["size_type"])
        by_name.setdefault(key, []).append(data)
    distinct = {k: sorted({h for h, _, _ in rows}) for k, rows in by_name.items()}
    return distinct, by_name


def compare(first, second):
    old_zip = json.loads((HERE.parent / "r415/offline.json").read_text())["verified_354_diagnostics_sha256"]
    new_zip = json.loads((HERE / "run.json").read_text())["artifact"]["digest"].split(":")[1]
    a, left = read(first, old_zip)
    b, right = read(second, new_zip)
    common = set(a) & set(b)
    changed = sorted(k for k in common if a[k] != b[k])
    extra = {}
    for name in ("zram", "zram_stats", "zcomp", "lz4k_ctx", "lz4kd_ctx", "rq", "uclamp_rq", "uclamp_bucket"):
        key = "struct " + name
        (first_hash, i, size), = left[key]
        (second_hash, j, other_size), = right[key]
        require(first_hash == second_hash and size == other_size, key)
        extra[name] = dict(bytes=size, id_354=i, id_355=j, layout_sha256=first_hash)
    return dict(counts=[len(a), len(b)], common=len(common), common_identical=len(common)-len(changed),
                added=sorted(set(b)-set(a)), removed=sorted(set(a)-set(b)), changed=changed,
                additional_checks=extra)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: compare_btf.py DIAGNOSTICS_354.zip DIAGNOSTICS_355.zip")
    result = compare(*sys.argv[1:])
    expected = json.loads((HERE / "btf.json").read_text())
    require(all(expected[k] == v for k, v in result.items()), "BTF observations differ")
    print(json.dumps(result, indent=2))
