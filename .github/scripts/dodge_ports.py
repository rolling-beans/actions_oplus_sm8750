#!/usr/bin/env python3
"""Verify the mrcxlinux preimages and reproduce the locked LZ4/ZSTD port baselines."""
from pathlib import Path
import subprocess as sp
import sys
import lz4_r2
import zstd_r2
from dodge_series import digest, require

ZSTD_CONTEXT = [
    (116, "zstd_parameters zstd_get_params(int level,",
     "zstd_compression_parameters zstd_get_cparams(int level,"),
    (117, "\tunsigned long long estimated_src_size);",
     "\tunsigned long long estimated_src_size, size_t dict_size);"),
    (9684, "                        cctxParams.useRowMatchFinder, cctxParams.enableDedicatedDictSearch,",
     "    if (!cdict)"),
    (9685, "                        customMem);", "        return NULL;"),
    (23279, "EXPORT_SYMBOL(zstd_get_params);", "EXPORT_SYMBOL(zstd_get_cparams);"),
]


def baseline(kernel, patches):
    lz4 = (patches / "001-lz4.patch").read_bytes()
    zstd = (patches / "002-zstd.patch").read_bytes()
    require(digest(lz4) == "8d0f2f5c196baa9f027116d4e0e99ab6f9257fc3477ec835bbfceaaa1e125f9a",
            "Wrong LZ4 patch")
    require(digest(zstd) == "0faf7d1cf541ed11ab59bd5cb67243d3c1b6bc7d2c3b7b7e0854679f64921e3f",
            "Wrong ZSTD patch")
    hc = kernel / "lib/lz4/lz4hc_compress.c"
    raw = hc.read_bytes()
    line = b"EXPORT_SYMBOL(LZ4_resetStreamHC);\n"
    require(digest(raw) == "a6670bc491e593d3ffcc5348cfcb4a35c039bf22587b8198dc6a5bdbf35958ae"
            and raw.count(line) == 1, "Unknown LZ4_resetStreamHC preimage")
    hc.write_bytes(raw.replace(line, b""))
    # Complete the terminating blank line of the binary patch.
    for flags in (["--check"], []):
        sp.run(["git", "apply", "-p1", *flags, "-"], input=lz4 + b"\n", cwd=kernel, check=True)

    # Same obsolete x86-only hunk excluded by the original workflow.
    text = zstd.decode()
    pos = text.index("diff --git a/lib/zstd/common/portability_macros.h b/lib/zstd/common/portability_macros.h")
    start = text.index("@@ -45,30 +46,35 @@", pos)
    stop = text.index("\n@@ ", start) + 1
    require(stop < text.index("\ndiff --git ", pos), "Unexpected ZSTD hunk boundary")
    lines = (text[:start] + text[stop:]).splitlines(True)
    for n, old, new in ZSTD_CONTEXT:
        require(lines[n - 1] == " " + old + "\n", "Only ZSTD context may change")
        lines[n - 1] = " " + new + "\n"
    data = "".join(lines).encode()
    require(digest(data) == "21a00a0cc3a1f4a9f081e71dd31758ed7d240a1e97b287437cbc60845dfca775",
            "Different ZSTD input")
    for flags in (["--dry-run"], []):
        sp.run(["patch", "--batch", "--forward", "--no-backup-if-mismatch", "-F0", "-p1", *flags],
               input=data, cwd=kernel, check=True)
    lz = lz4_r2.contract()
    z = zstd_r2.read_contract()
    zstd_r2.require(lz4_r2.inventory(kernel, lz), lz["baseline"], "LZ4 1.10.0")
    zstd_r2.require(zstd_r2.inventory(kernel), z["baseline"], "ZSTD 1.5.7")
    require(not any(kernel.rglob("*.rej")), "Outstanding patch rejects")
    print("Port preimages verified:", len(lz["baseline"]), len(z["baseline"]))


if __name__ == "__main__":
    baseline(*[Path(name).resolve() for name in sys.argv[1:]])
