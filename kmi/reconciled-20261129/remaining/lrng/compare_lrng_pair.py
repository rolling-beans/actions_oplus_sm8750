#!/usr/bin/env python3
"""Compare only a requested export's reachable captured genksyms type graph."""
from __future__ import annotations
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from replay_symtypes import read_records

REFERENCE = re.compile(r"^[tsueE]#[^\s]+$")


def reachable(records: dict[str, str], root: str) -> dict[str, list[str]]:
    paths = {root: [root]}
    todo = deque([root])
    while todo:
        name = todo.popleft()
        if name not in records:
            raise ValueError(f"Missing referenced record {name}, via {paths[name]}")
        for token in records[name].split():
            if REFERENCE.fullmatch(token) and token not in paths:
                paths[token] = paths[name] + [token]
                todo.append(token)
    return paths


def compare(classic: Path, lrng: Path, symbol: str) -> dict:
    a = read_records(classic.read_text())
    b = read_records(lrng.read_text())
    pa, pb = reachable(a, symbol), reachable(b, symbol)
    changed = {}
    for name in sorted(set(pa) & set(pb)):
        if a[name] != b[name]:
            opaque_a = "{ UNKNOWN }" in a[name]
            opaque_b = "{ UNKNOWN }" in b[name]
            kind = ("complete_to_opaque" if not opaque_a and opaque_b else
                    "opaque_to_complete" if opaque_a and not opaque_b else
                    "other_definition_change")
            changed[name] = {"kind": kind, "classic": a[name], "lrng": b[name],
                             "classic_path": pa[name], "lrng_path": pb[name]}
    return {
        "symbol": symbol,
        "classic": {"path": str(classic), "sha256": hashlib.sha256(classic.read_bytes()).hexdigest(),
                    "records": len(a), "reachable_records": len(pa)},
        "lrng": {"path": str(lrng), "sha256": hashlib.sha256(lrng.read_bytes()).hexdigest(),
                 "records": len(b), "reachable_records": len(pb)},
        "root_declaration_equal": a[symbol] == b[symbol],
        "common_reachable_definition_changes": changed,
        "only_classic_reachable": {k: {"definition": a[k], "path": pa[k]}
                                   for k in sorted(set(pa) - set(pb))},
        "only_lrng_reachable": {k: {"definition": b[k], "path": pb[k]}
                                for k in sorted(set(pb) - set(pa))},
        "limits": ["Type reachability is not the genksyms expansion order; use the original C engine for CRC replay.",
                   "A secondary node can become unreachable because its parent became opaque; only-common changes and closure additions are distinguished."]
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--classic", required=True, type=Path)
    p.add_argument("--lrng", required=True, type=Path)
    p.add_argument("--symbol", default="add_disk_randomness")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    result = compare(args.classic, args.lrng, args.symbol)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"out": str(args.out),
                      "root_declaration_equal": result["root_declaration_equal"],
                      "common_reachable_definition_changes": list(result["common_reachable_definition_changes"]),
                      "only_classic_reachable": len(result["only_classic_reachable"]),
                      "only_lrng_reachable": len(result["only_lrng_reachable"])}, indent=2))


if __name__ == "__main__":
    main()
