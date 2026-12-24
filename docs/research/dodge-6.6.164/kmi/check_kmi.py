#!/usr/bin/env python3
"""Offline check of the symbol versions used by the two dodge releases. Python 3.9+."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path
import sys

DIGEST = "fd24b58eaf60befeba1f1ed2e2b961e6932f900a6a1b33f1c54f74364093df71"

def read_tables():
    blob = Path(__file__).with_name("tables.json.xz").read_bytes()
    if hashlib.sha256(blob).hexdigest() != DIGEST:
        raise ValueError("unexpected SHA-256 for tables.json.xz")
    return json.loads(lzma.decompress(blob))

def read_kernel(path):
    result = {}
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        row = line.split()
        if len(row) < 3 or row[2] != "vmlinux":
            raise ValueError(f"{path}:{i}: expected a vmlinux-only symvers file")
        name, crc = row[1], int(row[0], 16)
        if name in result or not (0 <= crc <= 0xffffffff):
            raise ValueError(f"{path}:{i}: duplicate name or invalid CRC")
        result[name] = crc
    if "module_layout" not in result:
        raise ValueError("missing module_layout in input")
    return result

def check(release, kernel, early=False):
    selected = set(release["vendor_boot"] if early else release["imports"])
    required = {sym for mod in selected for sym in release["imports"][mod]}
    providers = {}
    overlap = set()
    for mod, symbols in release["exports"].items():
        if mod not in selected:
            continue
        for sym, value in symbols.items():
            if sym not in required:
                continue
            if sym in providers:
                raise ValueError("ambiguous module provider for " + sym)
            providers[sym] = (mod, value)
            if sym in kernel:
                overlap.add((sym, mod, value == kernel[sym]))
    imports, missing, wrong = set(), set(), set()
    depends = {mod:set() for mod in selected}
    for mod in sorted(selected):
        for sym, want in release["imports"][mod].items():
            imports.add(sym)
            if sym in kernel:
                src, got = "vmlinux", kernel[sym]
            elif sym in providers:
                src, got = providers[sym]
                depends[mod].add(src)
            else:
                missing.add((mod, sym, want))
                continue
            if got != want:
                wrong.add((mod, sym, want, src, got))
    direct = {entry[0] for entry in missing | wrong}
    blocked = direct.copy()
    while True:
        extra = {mod for mod, refs in depends.items() if refs & blocked} - blocked
        if not extra:
            break
        blocked |= extra
    return dict(n=len(selected), k=len(imports), missing=missing, wrong=wrong,
                direct=direct, indirect=blocked-direct, overlap=overlap)

def show(label, result):
    r = result
    print(f"{label} | modules={r['n']} symbols={r['k']} missing_names={len({e[1] for e in r['missing']})} crc_errors={len(r['wrong'])} overlap={len(r['overlap'])}")
    for mod, sym, want in sorted(r["missing"]):
        print(f"  MISSING  {mod} -> {sym} 0x{want:08x}")
    for mod, sym, want, src, got in sorted(r["wrong"]):
        print(f"  CRC      {mod} -> {sym} 0x{want:08x}, {src} gives 0x{got:08x}")
    for mod in sorted(r["indirect"]):
        print("  INDIRECT", mod)
    if r["overlap"]:
        print("  REVIEW duplicate providers in vmlinux and:", sorted({v[1] for v in r['overlap']}))
        for name, mod, matches in sorted(r["overlap"]):
            if not matches:
                print("  DUPLICATE WITH DIFFERENT CRC", name, mod)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symvers", nargs="?", type=Path, help="candidate vmlinux.symvers")
    parser.add_argument("--rom", choices=("13.1","13.2"), default="13.2", help="target when a candidate is supplied")
    args = parser.parse_args()
    d = read_tables()
    if args.symvers:
        kernel = read_kernel(args.symvers)
        checks = [check(d[args.rom],kernel)]
        show("candidate + "+args.rom, checks[0])
        if args.rom == "13.2":
            checks.append(check(d[args.rom],kernel,True))
            show("candidate + 13.2 vendor_boot", checks[1])
        if any(c['direct'] for c in checks):
            return 1
        return 2 if any(c["overlap"] for c in checks) else 0
    cases = [('13.1',False,False),('13.2',False,False),('13.2',True,False),
             ('13.2',False,True),('13.2',True,True)]
    for tag, stock, early in cases:
        k = d["13.2"]["vmlinux_exports"] if stock else d["baseline_subset"]
        r = check(d[tag],k,early)
        show(("stock 13.2" if stock else d["baseline"])+" + "+tag+(" vendor_boot" if early else ""),r)
        problem = tag == "13.2" and not stock and not early
        names = {"tty_port_tty_vhangup","xhci_portsc_readl","xhci_portsc_writel"} if problem else set()
        modules = {"cdc-acm.ko","usbserial.ko","rfcomm.ko","xhci-pci.ko"} if problem else set()
        if (r['wrong'] or r['direct'] != modules or {e[1] for e in r['missing']} != names
                or r['indirect'] != ({"ftdi_sio.ko"} if problem else set())):
            return 1
    print("Reference results reproduced. The known failures above are expected.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
