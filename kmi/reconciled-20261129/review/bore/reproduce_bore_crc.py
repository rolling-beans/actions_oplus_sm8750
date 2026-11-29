#!/usr/bin/env python3
"""Replay the BORE declaration matrix with the pinned kernel's genksyms."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("genksyms", type=Path)
parser.add_argument("--output", type=Path, default=Path("bore-crc-replay"))
args = parser.parse_args()
binary = args.genksyms.resolve()
base = Path(__file__).resolve().parent
inputs = json.loads((base / "probe-inputs.json").read_text())
expected = {
    "base": "0xc8eb9e9e", "uint": "0x096dd91d",
    "section_builtin": "0x9332f20d", "section_uint": "0xb874bc16",
    "section_suffix_builtin": "0xe85fa7e1", "section_suffix_uint": "0x06c6f032",
}
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
results = {}
for name, source in inputs.items():
    (out / (name + ".c")).write_text(source)
    types = out / (name + ".symtypes")
    result = subprocess.run([str(binary), "-w", "-D", "-T", str(types)],
                            input=source, text=True, capture_output=True, check=True)
    match = re.fullmatch(r"#SYMVER sysctl_sched_base_slice (0x[0-9a-f]+)\n", result.stdout)
    assert match and match[1] == expected[name], (name, result.stdout, result.stderr)
    results[name] = {"returncode": result.returncode, "stdout": result.stdout,
                     "stderr": result.stderr, "symtypes": types.read_text()}
output = {"genksyms_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(), "results": results}
(out / "replay.json").write_text(json.dumps(output, indent=2) + "\n")
print(json.dumps({name: expected[name] for name in inputs}, indent=2))
