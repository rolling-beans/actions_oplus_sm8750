#!/usr/bin/env python3
"""Read only archived ROM metadata and the diagnostic kernel's own artifacts."""
from collections import defaultdict
import csv
import hashlib
import io
import lzma
import mmap
import re
from pathlib import Path
import sys
import graphlib

DOC = Path(__file__).resolve().parents[2] / "docs/research/dodge-6.6.164"
sys.path.insert(0, str(DOC / "kmi"))
import check_kmi as rom

HASHES = {"dlkm": "44c60b4748d177a31cad2e0506c76cac46452a83d52fd4ffba439ecf32e2dc07",
          "early": "951a5c0a29dc77897a643d2a891cd3354bf0eee083c9888934dc5ca7b8955c5b"}
GPL = {"Dual BSD/GPL", "GPL", "GPL v2", "GPL and additional rights"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def rows(name):
    data = (DOC / f"evidence/modules/{name}.tsv.xz").read_bytes()
    require(hashlib.sha256(data).hexdigest() == HASHES[name], "Unexpected ROM metadata")
    return {r["file"]: r for r in csv.DictReader(io.StringIO(lzma.decompress(data).decode()), delimiter="\t")}


def values(text):
    return set(text.split(",")) - {""}


def norm(name):
    return name.removesuffix(".ko").replace("-", "_")


def inventory(release, early, kernel, table, suffix):
    meta = rows("early" if early else "dlkm")
    selected = set(release["vendor_boot"] if early else release["imports"])
    require(selected == meta.keys(), "Different module sets")
    names = {norm(name): name for name in meta}
    require(len(names) == len(meta), "Ambiguous module name")
    graph = {name: {names[x] for x in values(row["modules.dep"])} for name, row in meta.items()}
    # A cycle raises CycleError. Do not equate this topological order with init request order.
    order = list(graphlib.TopologicalSorter(graph).static_order())
    order_field = "order_normal" if early else "order_in_partition"
    closure_field = "closure_normal" if early else "closure_normal_dlkm"
    requests = {m for m, r in meta.items() if r[order_field]}
    closure = requests.copy()
    for mod in reversed(order):
        if mod in closure:
            closure.update(graph[mod])
    require(closure == {m for m, r in meta.items() if r[closure_field] == "1"}, "Different load closure")
    active = dict(release, imports={m: release["imports"][m] for m in closure})
    check = rom.check(active, kernel)
    providers = defaultdict(set)
    collisions = []
    for m in meta:
        for sym, crc in release["exports"].get(m, {}).items():
            providers[sym].add(m)
            if sym in kernel:
                collisions.append([m, sym, crc, kernel[sym]])
    missing_ns, namespaced, direct, soft_external = [], 0, 0, []
    for m, r in meta.items():
        imports = release["imports"][m]
        require("module_layout" in imports and len(imports) == int(r["imports"]), "Wrong import metadata")
        require(r["BTF"] == "1" and r["vermagic"].partition(" ")[2] == suffix, "BTF marker/vermagic " + m)
        require(values(r["license"]) and values(r["license"]) <= GPL, "License requires review " + m)
        require(len(release["exports"].get(m, {})) == int(r["gpl_exports"]) + int(r["regular_exports"]),
                "Incomplete export list " + m)
        edges = set()
        for symbol in imports:
            edges.update(providers.get(symbol, ()))
            item = table.get(symbol, ())
            if len(item) == 4:
                namespaced += 1
                if item[3] not in values(r["import_ns"]):
                    missing_ns.append([m, symbol, item[3]])
        require({norm(n) for n in edges} == values(r["direct_providers"]) and edges <= graph[m],
                "Direct dependency mismatch " + m)
        direct += len(edges)
        soft_external.extend([m, k] for k in sorted(values(r["softdep"]) - names.keys()))
    return {
        "modules": len(meta), "requests": len(requests), "closure": len(closure),
        "closure_imports": sum(len(release["imports"][m]) for m in closure),
        "closure_names": check["k"], "closure_direct_failed": sorted(check["direct"]),
        "closure_indirect_failed": sorted(check["indirect"]),
        "closure_blocklist_review": sorted(m for m in closure if meta[m]["blocklist"] == "1"),
        "direct_dependencies": direct, "expanded_dependencies": sum(map(len, graph.values())),
        "namespaced_vmlinux_imports": namespaced, "missing_namespaces": missing_ns,
        "kernel_module_export_collisions": collisions, "external_softdep_review": soft_external,
    }


def vermagic(image, release):
    # same_magic() ignores token zero only on the MODVERSIONS path with a CRC table.
    # Require a full built-in string, including the terminating NUL.
    with image.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        prefix = release.encode() + b" "
        start = 0
        matches = set()
        while True:
            pos = data.find(prefix, start)
            if pos < 0:
                break
            start = pos + len(prefix)
            end = data.find(b"\0", start, start + 256)
            if end > 0 and b"modversions" in data[start:end] and b"aarch64" in data[start:end]:
                matches.add(data[start:end].decode("ascii"))
        require(len(matches) == 1, "Missing or ambiguous built-in vermagic")
        return matches.pop()


def symbols(kout, kind):
    text = (kout / f"include/generated/gki_module_{kind}.h").read_text()
    start = text.index("static const char gki_" + kind + "_symbols[]")
    body = text[text.index("= {", start) + 3:].split("};", 1)
    require(len(body) == 2, "Unterminated GKI table")
    names = []
    for line in body[0].splitlines():
        if line.strip():
            match = re.fullmatch(r'\s*"([^"]+)",\s*', line)
            require(match, "Unknown GKI header syntax")
            names.append(match[1])
    require(names == sorted(set(names)), "Unsorted GKI symbols")
    return set(names)


def policy(release, all_rows, kernel, unprotected, protected):
    # These are conditional denials, not observations of the keyring.
    report = {}
    system = {m for m, r in all_rows.items() if r["partition"] == "system_dlkm"}
    for trust_system in (False, True):
        trusted = system if trust_system else set()
        protected_imports = set(kernel)
        for m in trusted:
            protected_imports.update(release["exports"].get(m, {}))
        revoked = protected_imports - unprotected if unprotected else set()
        report["system_trusted" if trust_system else "no_rom_key"] = {
            "restricted_imports": [[m, sym] for m in sorted(all_rows.keys() - trusted)
                                   for sym in sorted(release["imports"][m].keys() & revoked)],
            "restricted_exports": [[m, sym] for m in sorted(all_rows.keys() - trusted)
                                   for sym in sorted(release["exports"].get(m, {}).keys() & protected)]
                                  if unprotected else [],
        }
    return report


def analyze(kout, image, table, release):
    kernel = {name: int(r[0], 16) for name, r in table.items()}
    meta, boot = rows("dlkm"), rows("early")
    require(all(r["sha256"] == meta[m]["sha256"] and r["sig_marker"] == "0"
                for m, r in boot.items()), "Early file identity mismatch")
    require(all(r["sig_length"] == ("681" if r["partition"] == "system_dlkm" else "0")
                for r in meta.values()), "Signature markers changed")
    require(meta["zram.ko"]["modules.dep"] == "zsmalloc" and
            not any(int(meta[m]["blocklist"]) or m in boot for m in ("zram.ko", "zsmalloc.ko")),
            "ROM zRAM dependency changed")
    suffix = vermagic(image, (kout / "include/config/kernel.release").read_text().strip())
    allow = symbols(kout, "unprotected")
    protected = symbols(kout, "protected_exports")
    cases = policy(release, meta, kernel, allow, protected)
    dlkm = inventory(release, False, kernel, table, suffix)
    early = inventory(release, True, kernel, table, suffix)
    return {
        "dlkm": dlkm, "vendor_boot": early, "vermagic_suffix": suffix,
        "unprotected_count": len(allow), "protected_export_count": len(protected),
        "conditional_gki_denials": cases,
        "keyring_trust_observed": False, "runtime_loaded": False,
        "static_clear": not any(any(case.values()) for case in cases.values()) and
                        not any(r[k] for r in (dlkm, early) for k in
                                ("closure_direct_failed", "closure_indirect_failed",
                                 "missing_namespaces", "kernel_module_export_collisions")),
    }
