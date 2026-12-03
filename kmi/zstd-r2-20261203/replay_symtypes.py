#!/usr/bin/env python3
"""Replay captured .symtypes with the original genksyms CRC engine.

This is offline analysis. It changes neither the kernel source/configuration
nor any loader/Module.symvers. Only explicitly named type records can change in
the temporary variant. replay_genksyms.c imports already parsed declarations
and invokes the pinned source's unmodified export_symbol/expand_and_crc_sym.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


TYPE_NAMES = {"s": "struct", "u": "union", "e": "enum"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_records(text: str) -> dict[str, str]:
    records: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        key, separator, definition = line.partition(" ")
        if not separator or not definition.strip() or key in records:
            raise ValueError(f"Invalid/duplicate record on line {number}: {key}")
        if key == "override":
            raise ValueError("Reference overrides are not accepted for this analysis")
        records[key] = definition.rstrip()
    return records


def parse_symvers(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    pairs = re.findall(r"#SYMVER\s+([A-Za-z0-9_]+)\s+(0x[0-9a-fA-F]+)", text)
    if not pairs:
        pairs = [(fields[1], fields[0]) for line in text.splitlines()
                 if len(fields := line.split()) >= 2
                 and re.fullmatch(r"0x[0-9a-fA-F]+", fields[0])]
    for name, crc in pairs:
        value = f"0x{int(crc, 16):08x}"
        if name in result and result[name] != value:
            raise ValueError(f"Conflicting CRCs for {name}")
        result[name] = value
    if not result:
        raise ValueError("No CRC records found")
    return result


def run_engine(engine: Path, table: Path, symbols: list[str], dump: bool = False) -> dict:
    env = os.environ.copy()
    env.pop("GENKSYMS_REPLAY_DUMP", None)
    if dump:
        env["GENKSYMS_REPLAY_DUMP"] = "1"
    run = subprocess.run([str(engine), str(table), *symbols], text=True,
                         capture_output=True, env=env, timeout=60)
    if run.returncode:
        raise RuntimeError(f"CRC replay failed ({run.returncode}): {run.stderr}")
    values = parse_symvers(run.stdout)
    if set(values) != set(symbols):
        raise ValueError("Replay symbol set differs from requested symbol set")
    return {"crcs": values, "stdout": run.stdout, "stderr": run.stderr}


def build_engine(source: Path, target: Path) -> list[str]:
    harness = Path(__file__).with_name("replay_genksyms.c")
    command = ["gcc", "-O2", "-std=gnu11",
               "-DGENKSYMS_SOURCE=" + json.dumps(str(source.resolve())),
               str(harness), "-o", str(target)]
    run = subprocess.run(command, text=True, capture_output=True, timeout=60)
    if run.returncode:
        raise RuntimeError(f"Harness compilation failed: {run.stderr}")
    return command


def replay(args: argparse.Namespace) -> dict:
    source_text = args.symtypes.read_text()
    records = read_records(source_text)
    symbols = args.symbol or sorted(key for key in records if "#" not in key)
    if not symbols or len(symbols) != len(set(symbols)):
        raise ValueError("Empty or duplicate symbol list")
    for symbol in symbols:
        if symbol not in records or "#" in symbol:
            raise ValueError(f"Missing/non-export root: {symbol}")

    replacements: dict[str, str] = {}
    if args.replace_json:
        replacements = json.loads(args.replace_json.read_text())
        if not isinstance(replacements, dict):
            raise ValueError("Replacement JSON must be an object of record-key: definition")
    for key in args.opaque:
        if key in replacements:
            raise ValueError(f"Duplicate replacement for {key}")
        if len(key) < 3 or key[1] != "#" or key[0] not in TYPE_NAMES:
            raise ValueError(f"Only named struct/union/enum may become opaque: {key}")
        replacements[key] = f"{TYPE_NAMES[key[0]]} {key[2:]} {{ UNKNOWN }}"
    for key, definition in replacements.items():
        if key not in records or not isinstance(definition, str) or "\n" in definition:
            raise ValueError(f"Invalid replacement: {key}")
        if "#" not in key:
            raise ValueError("Changing export roots is deliberately unsupported")

    # Preserve every non-target line, including its original spacing/newline.
    variant_text = "".join(
        f"{line.split(' ', 1)[0]} {replacements[line.split(' ', 1)[0]]} \n"
        if line.split(" ", 1)[0] in replacements else line
        for line in source_text.splitlines(keepends=True)
    )
    variant_records = read_records(variant_text)
    if set(records) != set(variant_records):
        raise ValueError("Variant changed the record set")
    changed_records = sorted(k for k in records if records[k] != variant_records[k])
    if not set(changed_records) <= set(replacements):
        raise ValueError("An unrequested record changed")

    with tempfile.TemporaryDirectory(prefix="symtypes-replay-") as work:
        tmp = Path(work)
        engine = args.engine.resolve() if args.engine else tmp / "replay_genksyms"
        compile_command = build_engine(args.genksyms_source, engine) if not args.engine else None
        variant_path = tmp / "variant.symtypes"
        variant_path.write_text(variant_text)
        baseline = run_engine(engine, args.symtypes.resolve(), symbols, args.dump)
        variant = run_engine(engine, variant_path, symbols, args.dump)
        baseline_check = None
        if args.expected_symvers:
            expected = parse_symvers(args.expected_symvers.read_text())
            mismatches = {s: {"expected": expected.get(s), "replayed": baseline["crcs"][s]}
                          for s in symbols if baseline["crcs"][s] != expected.get(s)}
            baseline_check = {"reference": str(args.expected_symvers),
                              "sha256": sha256(args.expected_symvers),
                              "checked": len(symbols), "mismatches": mismatches}
            if mismatches:
                raise ValueError(f"Captured CRC baseline verification failed: {mismatches}")
        result = {
            "method": "Original genksyms read_reference + export_symbol; imported nodes declared",
            "symtypes": str(args.symtypes), "symtypes_sha256": sha256(args.symtypes),
            "genksyms_source": str(args.genksyms_source) if args.genksyms_source else None,
            "genksyms_source_sha256": sha256(args.genksyms_source) if args.genksyms_source else None,
            "harness_sha256": sha256(Path(__file__).with_name("replay_genksyms.c")),
            "engine_sha256": sha256(engine), "compile_command": compile_command,
            "record_count": len(records), "symbol_count": len(symbols),
            "changed_records": {k: {"before": records[k], "after": variant_records[k]}
                                for k in changed_records},
            "baseline": baseline, "variant": variant,
            "changed_exports": {s: {"before": baseline["crcs"][s], "after": variant["crcs"][s]}
                                for s in symbols if baseline["crcs"][s] != variant["crcs"][s]},
            "baseline_verification": baseline_check,
            "limits": ["Offline token-graph replay, not code generation, linking, module loading or runtime testing.",
                       "CRC agreement alone does not establish deployability or functional equivalence."]
        }
    if args.variant_out:
        args.variant_out.write_text(variant_text)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symtypes", type=Path, required=True)
    parser.add_argument("--symbol", action="append", default=[])
    engine = parser.add_mutually_exclusive_group(required=True)
    engine.add_argument("--engine", type=Path, help="Already built offline harness executable")
    engine.add_argument("--genksyms-source", type=Path, help="Pinned genksyms.c; compiles only tiny host harness")
    parser.add_argument("--opaque", action="append", default=[], help="e.g. s#ZSTD_CCtx_s")
    parser.add_argument("--replace-json", type=Path, help="Mapping of exact type keys to replacement token definitions")
    parser.add_argument("--expected-symvers", type=Path, help="Real .cmd, .symver or vmlinux.symvers for baseline verification")
    parser.add_argument("--variant-out", type=Path)
    parser.add_argument("--dump", action="store_true", help="Retain expanded token streams in report stderr")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = replay(args)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"out": str(args.out), "symbol_count": result["symbol_count"],
                      "changed_records": list(result["changed_records"]),
                      "changed_exports": result["changed_exports"]}, indent=2))


if __name__ == "__main__":
    main()
