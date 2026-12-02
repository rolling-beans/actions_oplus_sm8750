#!/usr/bin/env python3
"""Compare all existing linked kernel exports against a verified historical run."""
import hashlib
import json
from pathlib import Path
import sys

def main():
    evidence, symvers = map(Path, sys.argv[1:3])
    reference = json.loads(Path(__file__).with_name("vpnhide-v3-reference.json").read_text())
    contract = json.loads(Path(__file__).with_name("vpnhide-v3-source-contract.json").read_text())
    rows = {}
    for line in symvers.read_text().splitlines():
        fields = line.split()
        assert len(fields) >= 4, line
        crc, name = fields[:2]
        assert name not in rows, name
        rows[name] = [f"0x{int(crc,16):08x}", *fields[2:]]
    base = {name: fields for name, fields in rows.items() if not name.startswith("vpnhide_")}
    native = set(rows) - set(base)
    expected_native = set().union(*map(set, contract["backend_exports_by_object"].values()))
    canonical = "".join(name+"\t"+"\t".join(base[name])+"\n" for name in sorted(base)).encode()
    digest = hashlib.sha256(canonical).hexdigest()
    gates = {"reference_count": len(base) == reference["non_vpnhide_count"],
             "reference_fingerprint": digest == reference["canonical_sha256"],
             "exact_native_exports": native == expected_native}
    result = {"status": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "reference": reference, "observed_count": len(base), "observed_fingerprint": digest,
              "missing_native": sorted(expected_native-native), "unexpected_native": sorted(native-expected_native),
              "private_module_imports_checked": False}
    (evidence/"reference-report.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result,indent=2))
    return 0 if all(gates.values()) else 1

if __name__ == "__main__":
    sys.exit(main())
