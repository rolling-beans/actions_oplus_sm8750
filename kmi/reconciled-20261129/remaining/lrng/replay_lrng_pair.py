#!/usr/bin/env python3
"""Reproduce the observed LRNG CRC difference from two real object captures.

Only measured differences in the add_disk_randomness closure are transferred.
No search for arbitrary CRC-fitting declarations or kernel modification occurs.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from replay_symtypes import read_records, parse_symvers, run_engine, build_engine
from compare_lrng_pair import reachable, compare


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair-evidence", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--engine", type=Path)
    args = parser.parse_args()
    evidence = args.pair_evidence.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    classic_path = evidence / "objects/drivers/char/random.symtypes"
    lrng_path = evidence / "objects/drivers/char/lrng/lrng_interface_random_kernel.symtypes"
    classic = read_records(classic_path.read_text())
    lrng = read_records(lrng_path.read_text())
    root = "add_disk_randomness"
    ca, cb = reachable(classic, root), reachable(lrng, root)
    differences = sorted(k for k in set(ca) & set(cb) if classic[k] != lrng[k])
    additional = sorted(set(ca) - set(cb))
    assert not set(cb) - set(ca), "Unexpected reverse-only reachable records"
    assert classic[root] == lrng[root]
    assert classic["s#timer_rand_state"] == lrng["s#timer_rand_state"]
    assert len(differences) == 23 and len(additional) == 158
    for key in differences:
        assert key.startswith(("s#", "e#", "u#"))
        tag = {"s": "struct", "e": "enum", "u": "union"}[key[0]]
        assert lrng[key] == f"{tag} {key[2:]} {{ UNKNOWN }}"
        assert "{ UNKNOWN }" not in classic[key]

    restored = dict(lrng)
    for key in differences + additional:
        restored[key] = classic[key]
    shrunk = dict(classic)
    for key in differences:
        shrunk[key] = lrng[key]
    assert {k: restored[k] for k in reachable(restored, root)} == {k: classic[k] for k in ca}
    assert {k: shrunk[k] for k in reachable(shrunk, root)} == {k: lrng[k] for k in cb}

    paths = {
        "lrng_restored_classic_graph": args.out_dir / "pair-lrng-restored-classic-graph.symtypes",
        "classic_with_lrng_opacity": args.out_dir / "pair-classic-with-lrng-opacity.symtypes",
    }
    for label, records in [("lrng_restored_classic_graph", restored),
                           ("classic_with_lrng_opacity", shrunk)]:
        paths[label].write_text("".join(f"{key} {value} \n" for key, value in records.items()))
    shared = sorted(k for k in set(classic) & set(lrng) if "#" not in k)

    with tempfile.TemporaryDirectory(prefix="lrng-pair-replay-") as temp:
        engine = args.engine.resolve() if args.engine else Path(temp) / "replay_genksyms"
        if not args.engine:
            build_engine(evidence / "source/scripts/genksyms/genksyms.c", engine)
        baseline = {}
        for label, records, table, cmd in [
            ("classic", classic, classic_path, evidence / "objects/drivers/char/.random.o.cmd"),
            ("lrng", lrng, lrng_path, evidence / "objects/drivers/char/lrng/.lrng_interface_random_kernel.o.cmd"),
        ]:
            roots = sorted(k for k in records if "#" not in k)
            value = run_engine(engine, table, roots)
            assert value["crcs"] == parse_symvers(cmd.read_text()), f"{label} baseline mismatch"
            baseline[label] = value
        variants = {label: run_engine(engine, path, shared) for label, path in paths.items()}
        assert variants["lrng_restored_classic_graph"]["crcs"] == {
            k: baseline["classic"]["crcs"][k] for k in shared}
        assert variants["classic_with_lrng_opacity"]["crcs"] == {
            k: baseline["lrng"]["crcs"][k] for k in shared}
        assert baseline["classic"]["crcs"][root] == "0x09626c97"
        assert baseline["lrng"]["crcs"][root] == "0xf6e7347d"
        result = {
            "status": "CAUSAL_BIDIRECTIONAL_REPLAY_CONFIRMED",
            "method": "Original genksyms C engine; changes transferred only from measured reachable type records",
            "engine_sha256": hashlib.sha256(engine.read_bytes()).hexdigest(),
            "genksyms_source_sha256": hashlib.sha256((evidence / "source/scripts/genksyms/genksyms.c").read_bytes()).hexdigest(),
            "classic_reachable_count": len(ca), "lrng_reachable_count": len(cb),
            "changed_common_records": differences, "classic_additional_dependencies": additional,
            "timer_rand_state_same_in_both": classic["s#timer_rand_state"],
            "baseline": baseline, "variants": variants,
            "variant_files_sha256": {label: hashlib.sha256(path.read_bytes()).hexdigest() for label, path in paths.items()},
            "limits": ["The 23-record difference plus dependency closure is a sufficient measured set; individual necessity/minimality was not tested.",
                       "The classic object and LRNG object were built separately, never linked as duplicate providers.",
                       "The analysis does not restore classic RNG behavior, approve CRC changes, or test module loading/runtime behavior."]
        }
    (args.out_dir / "pair-causal-replay-reproduced.json").write_text(json.dumps(result, indent=2) + "\n")
    (args.out_dir / "pair-closure-comparison.json").write_text(json.dumps(compare(classic_path, lrng_path, root), indent=2) + "\n")
    print(json.dumps({"status": result["status"], "changed_common_records": len(differences),
                      "additional_dependencies": len(additional),
                      "classic_crc": baseline["classic"]["crcs"][root],
                      "lrng_crc": baseline["lrng"]["crcs"][root]}, indent=2))


if __name__ == "__main__":
    main()
