#!/usr/bin/env python3
"""Read-only post-link diagnostics. Preserve the independent strict gate."""
from collections import defaultdict
import hashlib
import json
import lzma
import os
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile

import dodge_gate as gate
import dodge_modules as dm
from dependency_kmi_gate import config, digest, diff, symvers
from production_refresh import dump, IMAGE

R3 = dm.DOC / "evidence/r3"
OLD = {"exact_rc2_build_config", "exact_rc2_linked_exports"}
PAIR = {"module_policy_and_dependencies", "all_13_2_and_early", "unique_zsmalloc"}
STOCK_DER = "370041eabf9f7bff6e66b5c18b305143ffd04d34f3145eb0cbebc75a15ba3f61"
STOCK_SPKI = "5ad321e4d51b320ec6a0c526ce11cc40c8a8ee0c75baaf7b1f5847885bbd94ce"
SOURCE = {
    "certs/system_keyring.c": "2b56aa9066e5bae4c27ded90d34fabd5d4c748d8767f0189b4f5a9390e19a91f",
    "certs/system_certificates.S": "23b927e393266e50fc790f4763dc6558c81df8cd62f91baf418960b21aeb87cb",
    "crypto/asymmetric_keys/x509_loader.c": "331a2399d2e14305d836eae6aa3945eaffba0d1be3babe3bf2c389158d62b081",
    "kernel/module/signing.c": "f7ab53d8454c6564578f54e72866aa671513c5cb38c8cc4a5511a7354269177f",
    "kernel/module/gki_module.c": "fe29ab30b710549ffd4457df5d511adb74ec815c7ab8a22fc23ec7139e61ee86",
    "kernel/module/main.c": "2b52dfd59e0ae2f007557d999c52db38c1d6ac9555d2870b530f50e51f9f7a4e",
}
PINS = {
    "preboot/cms.json": "8140c935f6df5aea2c05fa9adb65530c8d9c0d82513f608a4284c6dc6c8e9ca8",
    "preboot/ota.json": "b85bab7de0d66aacf38e32a492f0af0a5bce2448019fae957b2d24fe2577289f",
    "preboot/review.json": "e4578a1eb294aee5db714ae4429511b9b8db8c51e4b2a57d38a435b4d6d37bb5",
    "350/reports.json": "81b55aed10c76fdc2d64e0c395d9cfa9eccabefcd1d22c79a97c7a4194f095fc",
    "350/kernel.config.xz": "e44b55ae1e4ca7642135b74b3d524c46152eff283792ad406d58b299c63c4651",
    "350/vmlinux.symvers.xz": "1a422694e5481145d8cec6964d0e9751760327d076611ad1b0465259c833ded2",
}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ref(name):
    data = (R3 / name).read_bytes()
    need(sha(data) == PINS[name], name)
    return json.loads(data) if name.endswith(".json") else lzma.decompress(data)


def public_fingerprints(der):
    def openssl(data, *args):
        return sp.run(["openssl", *args], input=data, capture_output=True, check=True).stdout
    need(openssl(der, "x509", "-inform", "DER", "-outform", "DER") == der, "DER round trip")
    public = openssl(der, "x509", "-inform", "DER", "-pubkey", "-noout")
    spki = openssl(public, "pkey", "-pubin", "-outform", "DER")
    return {"der_sha256": sha(der), "spki_sha256": sha(spki), "bytes": len(der)}


def certs(block, split, signing_der, extra):
    """Match the two .incbin inputs. Padding is part of module_cert_size."""
    need(0 < split <= len(block) and split == (len(signing_der) + 7) // 8 * 8, "module size")
    need(block[:split] == signing_der.ljust(split, b"\0") and block[split:] == extra,
         "linked certificate bytes")
    padding = split - len(signing_der)
    records = []
    for origin, raw in (("module", signing_der), ("additional", extra)):
        while raw:
            need(len(raw) >= 4 and raw[:2] == b"\x30\x82", "X.509 list header")
            length = 4 + int.from_bytes(raw[2:4], "big")
            need(length <= len(raw), "X.509 list truncated")
            records.append(dict(public_fingerprints(raw[:length]), origin=origin,
                                reachable_by_list_parser=origin == "module" or not padding))
            raw = raw[length:]
        if origin == "module":
            need(len(records) == 1, "one module signing certificate required")
    return {"certificates": records, "module_padding": padding,
            "parser_stops_on_padding": bool(padding), "unreachable_extra_bytes": len(extra) if padding else 0,
            "stock_der_in_list": any(r["der_sha256"] == STOCK_DER for r in records),
            "stock_spki_in_list": any(r["spki_sha256"] == STOCK_SPKI for r in records)}


def locations(elf):
    names = {"_text", "system_certificate_list", "system_certificate_list_size", "module_cert_size"}
    result = {}
    with sp.Popen(["readelf", "-Ws", elf], stdout=sp.PIPE, text=True, errors="replace") as proc:
        for line in proc.stdout:
            fields = line.split()
            if len(fields) == 8 and fields[-1] in names and fields[6] != "UND":
                name = fields[-1]
                need(name not in result, "duplicate " + name)
                result[name] = int(fields[1], 16)
        need(proc.wait() == 0 and result.keys() == names, "missing ELF symbols")
    return result


def linked_bytes(elf, image, symbols):
    """Map symbol VAs via PT_LOAD in vmlinux and independently via _text in the raw Image."""
    with elf.open("rb") as f, image.open("rb") as img:
        header = f.read(64)
        need(header[:6] == b"\x7fELF\x02\x01" and header[18:20] == b"\xb7\0", "AArch64 ELF64")
        offset, = struct.unpack_from("<Q", header, 32)
        size, count = struct.unpack_from("<HH", header, 54)
        need(size == 56 and 0 < count < 1024, "ELF program headers")
        f.seek(offset)
        loads = [struct.unpack("<II6Q", f.read(size)) for _ in range(count)]
        img.seek(56)
        need(img.read(4) == b"ARM\x64", "arm64 Image magic")

        def pair(name, n):
            va = symbols[name]
            matches = [p[2] + va - p[3] for p in loads
                       if p[0] == 1 and p[3] <= va and va + n <= p[3] + p[5]]
            need(0 < n <= 1048576 and len(matches) == 1 and va >= symbols["_text"], name + " bounds")
            f.seek(matches[0])
            img.seek(va - symbols["_text"])
            raw = f.read(n)
            need(len(raw) == n and raw == img.read(n), name + " ELF/Image mismatch")
            return raw
        total = int.from_bytes(pair("system_certificate_list_size", 8), "little")
        split = int.from_bytes(pair("module_cert_size", 8), "little")
        return pair("system_certificate_list", total), split


def trust(w):
    kout, image, src = w / "kout", w / IMAGE, w / "kernel_workspace/common"
    elf = kout / "vmlinux"
    for name, value in SOURCE.items():
        need(digest(src / name) == value, "recheck source " + name)
    cfg = config(kout / ".config")
    required = {"MODULE_SIG": "y", "MODULE_SIG_PROTECT": "y", "MODULE_SIG_FORCE": "n",
                "SYSTEM_TRUSTED_KEYRING": "y", "SYSTEM_TRUSTED_KEYS": '""',
                "SYSTEM_EXTRA_CERTIFICATE": "n", "SECONDARY_TRUSTED_KEYRING": "n"}
    need(all(cfg.get("CONFIG_" + n) == v for n, v in required.items()), "signature configuration")
    symbols = locations(elf)
    data, split = linked_bytes(elf, image, symbols)
    result = certs(data, split, (kout / "certs/signing_key.x509").read_bytes(),
                   (kout / "certs/x509_certificate_list").read_bytes())
    need(ref("preboot/cms.json")["der"] == STOCK_DER, "ROM signing certificate")
    result.update(source_sha256=SOURCE, profile=required, stock_der_sha256=STOCK_DER,
                  stock_spki_sha256=STOCK_SPKI, module_region_size=split,
                  image_list_offset=symbols["system_certificate_list"] - symbols["_text"],
                  list_size=len(data), list_sha256=sha(data), vmlinux_sha256=digest(elf),
                  image_sha256=digest(image), keys_loaded=None, rom_key_trusted=None,
                  module_acceptance=None, release_allowed=False)
    return result


def first_requests(kout, table):
    """Check the two synchronous requests separately from the whole-inventory gate."""
    dl, early = dm.rows("dlkm"), dm.rows("early")
    rel = dm.rom.read_tables()["13.2"]
    cms, ota = ref("preboot/cms.json"), ref("preboot/ota.json")
    excluded = set(map(dm.norm, ref("preboot/review.json")["model"]["system_exclusions"]))
    system = sorted(n for n, r in dl.items() if r["partition"] == "system_dlkm")
    need(cms["verified"] == len(system) == 95 and cms["der"] == STOCK_DER and
         cms["files"] == {n: dl[n]["sha256"] for n in system}, "ROM signatures")
    index = ota["dlkm"]["system_dlkm"]
    need(index["sorted"] and sha("".join(n + "\n" for n in system).encode()) ==
         index["order_sha256"], "system order")
    gki = [n for n in system if dm.norm(n) not in excluded]
    vendor = sorted((n for n, r in dl.items() if r["partition"] == "vendor_dlkm"
                     and r["order_in_partition"] and r["blocklist"] == "0"),
                    key=lambda n: int(dl[n]["order_in_partition"]))
    need(len(gki) == 90 and len(vendor) == 360 and gki[0] == "6lowpan.ko"
         and vendor[0] == "msm_sysstats.ko", "unexpected first requests")
    names = {dm.norm(n): n for n in dl}
    need(len(names) == len(dl) == len(rel["imports"]) == 593 and len(early) == 399, "ROM counts")
    normal = {n for n, r in early.items() if r["closure_normal"] == "1"}
    need(len(normal) == 125, "early closure")
    kernel = {n: int(row[0], 16) for n, row in table.items()}
    policy = dm.policy(rel, dl, kernel, dm.symbols(kout, "unprotected"),
                       dm.symbols(kout, "protected_exports"))
    report = {}
    for name in (gki[0], vendor[0]):
        deps = {names[n] for n in dm.values(dl[name]["modules.dep"])}
        group = deps | {name}
        need((not deps if name == gki[0] else len(deps) == 9 and deps <= normal)
             and not group.intersection({"zram.ko", "zsmalloc.ko"}), "first dependency set")
        need(all(early[m]["sha256"] == dl[m]["sha256"] for m in deps), "early identity")
        imports = {m: rel["imports"][m] for m in sorted(group)}
        checked = dm.rom.check(dict(rel, imports=imports), kernel)
        ns = [[m, sym, table[sym][3]] for m in imports for sym in sorted(imports[m])
              if len(table.get(sym, ())) == 4 and table[sym][3] not in dm.values(dl[m]["import_ns"])]
        restrictions = {scenario: {k: [x for x in hits if x[0] in group] for k, hits in cases.items()}
                        for scenario, cases in policy.items()}
        failures = {k: sorted(checked[k]) for k in ("missing", "wrong", "overlap", "direct", "indirect")}
        clear = not ns and not any(failures.values()) and not any(
            rows for values in restrictions.values() for rows in values.values())
        report[name] = dict(dependencies=sorted(deps), already_in_early_set=sorted(group & normal),
                            files={m: dl[m]["sha256"] for m in sorted(group)},
                            request_imports=len(imports[name]), closure_import_names=checked["k"],
                            namespaced={s: table[s][3] for s in imports[name] if len(table.get(s, ())) == 4},
                            missing_namespaces=ns, restrictions=restrictions, problems=failures,
                            static_clear_both_hypotheses=clear, runtime_result=None)
    return report


def classify(checks, delta, raw_pair):
    reference = ref("350/reports.json")["linked-report.json"]["checks"]
    failed = {k for k, v in checks.items() if v is not True}
    known = OLD if not any(delta.values()) else set()
    overlap = PAIR if raw_pair else set()
    return dict(strict_failed=sorted(failed), repeated_343_differences=sorted(failed & known),
                isolated_provider_conflict=sorted(failed & overlap),
                unclassified=sorted(failed - known - overlap), absent_checks=sorted(reference.keys() - checks),
                added_checks=sorted(checks.keys() - reference), changed_checks=diff(reference, checks))


def collect(w):
    out, kout = w / "production-evidence", w / "kout"
    result = {"status": "REVIEW_REQUIRED", "release_allowed": False, "boot_tested": False,
              "head": os.environ.get("GITHUB_SHA"), "run": os.environ.get("GITHUB_RUN_ID"),
              "runtime_provider": None, "runtime_writeback": None, "errors": {}}
    checks = result["diagnostic_checks"] = {}
    # Do not let a failed probe hide the results of a different probe.
    trust_data = None
    try:
        trust_data = trust(w)
        dump(out / "trust-review.json", trust_data)
        checks["complete_certificate_path"] = not trust_data["unreachable_extra_bytes"]
    except Exception as exc:
        result["errors"]["certs"] = str(exc)
    try:
        requests = first_requests(kout, symvers(kout / "vmlinux.symvers"))
        dump(out / "first-requests.json", requests)
        checks["synchronous_requests"] = all(x["static_clear_both_hypotheses"] for x in requests.values())
    except Exception as exc:
        result["errors"]["requests"] = str(exc)
    try:
        reference = ref("350/reports.json")
        current = gate.load(out / "linked-report.json")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "reference"
            path.write_bytes(ref("350/kernel.config.xz"))
            cfg = diff(config(path), config(kout / ".config"))
            path.write_bytes(ref("350/vmlinux.symvers.xz"))
            exports = diff(symvers(path), symvers(kout / "vmlinux.symvers"))
        changes = result["changes_since_350"] = {"config": cfg, "symvers": exports}
        # Only attribute failures to the stock pair when all full reports reproduce.
        names = ("module-review.json", "rom-review.json", "kmi-13.2.json", "zram-provider.json")
        matches = result["same_as_350"] = {n: gate.load(out / n) == reference[n]
                                            for n in (*names, "kmi-13.1.json", "btf-delta.json")}
        checks["same_rom_and_btf"] = all(matches.values())
        checks["same_config_and_exports"] = not any(changes.values())
        result["strict"] = c = classify(current["checks"], changes, all(matches[n] for n in names))
        checks["same_strict_gate"] = not (c["unclassified"] or c["changed_checks"])
        checks["unchanged_scope"] = (current["status"] == "REVIEW_REQUIRED" and
                                     current["release_allowed"] is False and current["boot_tested"] is False)
        result["image_sha256"] = current["image_sha256"]
        checks["linked_image"] = bool(trust_data and trust_data["image_sha256"] == current["image_sha256"])
    except Exception as exc:
        result["errors"]["strict"] = str(exc)
    dump(out / "diagnostic-review.json", result)
    print("R3.3 REVIEW_REQUIRED", checks, result["errors"], flush=True)
    return result


def review(w):
    result = collect(w)
    need(not result["errors"] and all(result["diagnostic_checks"].values()),
         "new or incomplete R3.3 evidence")


if __name__ == "__main__":
    review(Path(sys.argv[1]).resolve())
