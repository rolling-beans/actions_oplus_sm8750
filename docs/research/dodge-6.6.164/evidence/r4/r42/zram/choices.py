#!/usr/bin/env python3
"""Exercise the actual arm64 olddefconfig in an isolated output directory."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

NAMES = dict(LZORLE="lzo-rle", LZ4="lz4", LZ4HC="lz4hc", LZO="lzo",
             ZSTD="zstd", **{"842":"842"}, LZ4K=None, LZ4KD=None)
CHOICE = "CONFIG_ZRAM_DEF_COMP"
FIXED = ("ZRAM", "ZSMALLOC", "ZSMALLOC_CHAIN_SIZE", "SWAP", "ZRAM_WRITEBACK", "ZRAM_MULTI_COMP",
         "CRYPTO_LZ4", "CRYPTO_LZ4K", "CRYPTO_LZ4KD", "CRYPTO_LZO", "CRYPTO_LZ4HC", "CRYPTO_ZSTD",
         "CRYPTO_842")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def probe(kernel, config, scripts):
    sys.path.insert(0, str(scripts))
    import dodge_gate as gate
    stock = gate.load(gate.DOC / "evidence/r3/r35/zram.json")
    path = "drivers/block/zram/Kconfig"
    raw = config.read_bytes()
    gate.need(digest(raw) == stock["config_sha256"] and
              digest((kernel/path).read_bytes()) == stock["source_sha256"][path], "source and input")
    starting = gate.prod.config(config)
    result = {}
    with tempfile.TemporaryDirectory() as work:
        cfg = Path(work) / ".config"
        for name, wanted in NAMES.items():
            cfg.write_bytes(raw)
            if name != "LZORLE":
                sp.run([kernel/"scripts/config", "--file", cfg, "--disable", "ZRAM_DEF_COMP_LZORLE",
                        "--enable", "ZRAM_DEF_COMP_" + name], check=True)
            run = sp.run(["make", "-s", "-C", kernel, "ARCH=arm64", "LLVM=1",
                          "CROSS_COMPILE=aarch64-linux-gnu-", "HOSTCC=gcc", "HOSTLD=ld",
                          "O="+work, "olddefconfig"], capture_output=True, text=True)
            gate.need(run.returncode == 0, run.stderr[-512:])
            current = gate.prod.config(cfg)
            if name == "LZORLE":
                default = current
            changes = gate.diff(default, current)
            value = json.loads(current[CHOICE])
            gate.need(all(current["CONFIG_"+k] == starting["CONFIG_"+k] for k in FIXED), "fixed options")
            gate.need(all(k.startswith(CHOICE) for k in changes), "other local differences")
            gate.need(value == (wanted or "lzo-rle") and ((CHOICE+"_"+name in current)
                      == (wanted is not None)), name)
            gate.need(cfg.read_text().splitlines().count("# CONFIG_ZRAM_WRITEBACK is not set") == 1, "WB")
            result[name] = dict(resolved=value, exists=wanted is not None, local_delta=changes)
    return dict(input_sha256=digest(raw), kconfig_sha256=stock["source_sha256"][path],
                compared_options={"CONFIG_"+k:starting["CONFIG_"+k] for k in FIXED},
                local_reference_differences=len(gate.diff(starting, default)), attempts=result)


if __name__ == "__main__":
    print(json.dumps(probe(*(Path(a).resolve() for a in sys.argv[1:])), indent=2, sort_keys=True))
