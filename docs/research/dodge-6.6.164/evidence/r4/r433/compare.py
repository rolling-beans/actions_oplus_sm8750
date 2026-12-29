#!/usr/bin/env python3
"""Offline only. Compare a pinned crDroid DTBO with the saved SMEM and sysfs observations."""
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import runpy
import struct
import sys

if not __debug__:
    raise RuntimeError("Run without -O")

here = Path(__file__).resolve().parent
dt = runpy.run_path(str(here.parent / "r424" / "compare.py"))
PIN = "6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d"
# These two names are working associations, not a confirmed alias or a SID field in SMEM.
ASSUMED = {"PMIH010X": "PM8750B", "PMD802X": "PMD8028"}


def group(overlay):
    active = {}
    counts = Counter()
    for path, props in overlay.items():
        if path.startswith("/__") or dt["st"](props.get("compatible", b"")) != "qcom,spmi-pmic":
            continue
        node = path.rsplit("/", 1)[-1]
        status = dt["st"](props.get("status", b"okay"))
        counts[status] += 1
        if status not in ("ok", "okay"):
            continue
        sid, kind = dt["u"](props["reg"])
        assert kind == 0 and sid == int(node.rsplit("@", 1)[1], 16)
        assert sid not in active
        active[sid] = node
    return dict(sorted(active.items())), dict(counts)


def matches(nodes, rows, ordered):
    names = [entry.split(",")[1].split("@")[0].upper() for entry in nodes.values()]
    normal = [ASSUMED.get(name, name) for name in names]
    tests = 0
    omitted = []
    for keep in combinations(range(len(nodes)), len(rows)):
        tests += 1
        sample = [normal[i] for i in keep]
        if Counter(sample) != Counter(rows) or (ordered and sample != rows):
            continue
        omitted.append([sid for i, sid in enumerate(nodes) if i not in keep])
    return {"tested": tests, "omitted_sids": omitted}


def compare(d, live, fw):
    if hashlib.sha256(d).hexdigest() != PIN:
        raise ValueError("unexpected DTBO")
    count, = struct.unpack_from(">I", d, 16)
    assert count == 6 and live["dtbo_index"] == 2
    cases = []
    for i in range(count):
        length, start = struct.unpack_from(">II", d, 32 + 32*i)
        t = dt["parse"](d[start:start+length])
        if i == live["dtbo_index"]:
            assert 40 in dt["u"](t["/"]["oplus,hw-id"])
            assert 23821 in dt["u"](t["/"]["oplus,project-id"])
        cases.append(group(t))
    assert all(c == cases[0] for c in cases)
    nodes, status = cases[0]
    primary = [r for r in live["spmi"] if r["bus"] == 0]
    assert len(primary) == len(nodes) == 12
    assert {r["sid"]: r["node"] for r in primary} == nodes
    unbound = sorted(r["sid"] for r in primary if r["driver"] is None)
    # Transcribed subset from pinned Linux drivers/soc/qcom/socinfo.c.
    models = {65:"PM8010", 69:"PM8550VS", 70:"PM8550VE", 72:"PMR735D",
              73:"PM8550", 74:"PMK8550", 86:"PM8750B", 87:"PMD8028"}
    rows = live["smem"]["rows"]
    ids = [65 if line == "PM8010 1.3" else int(line.removeprefix("unknown (").removesuffix(")"))
           for line in rows]
    assert ids == live["smem"]["model_codes"]
    projected = [models[n] for n in ids]
    assert projected == live["smem"]["decoded"]
    assert len(projected) == 10
    xbl = fw["offline"]["xbl"]
    assert xbl[0]["declared"] == xbl[1]["declared"]
    xnames = {int(k,16): v.split("@")[0].upper() for k,v in xbl[0]["declared"].items()}
    assert xnames.keys() == nodes.keys()
    unordered = matches(nodes, projected, False)
    return dict(overlays=count, status_default_okay=status,
                all_six_same_active_map=True, smem_counts=dict(Counter(projected)),
                xbl_ve_count=sum(n == "PM8550VE" for n in xnames.values()),
                unbound=unbound, assumed=ASSUMED, unordered=unordered,
                ascending_sid=matches(nodes, projected, True),
                unbound_is_candidate=unbound in unordered["omitted_sids"])


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if path.is_symlink() or not path.is_file() or path.stat().st_size != 25165824:
        raise ValueError("expected an ordinary 24 MiB dtbo.img")
    observed = json.loads((here / "result.json").read_text())
    firmware = json.loads((here.parent / "r429" / "result.json").read_text())
    print(json.dumps(compare(path.read_bytes(), observed, firmware), sort_keys=True, indent=2))
