#!/usr/bin/env python3
"""Read a diagnostic workspace and matching sources. Run only a pinned display probe on the host."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r34"))
from bpf37 import BTF, require, sha

ZCOMP = "794445c5b07edf551f345bd74b0af36970871a03b4286748a96ca7ef503df2e4"
SOURCES = """drivers/block/zram/zcomp.c drivers/block/zram/zram_drv.c
drivers/block/zram/zram_drv.h drivers/block/zram/Makefile drivers/block/zram/Kconfig
mm/zsmalloc.c crypto/lz4k.c crypto/lz4kd.c crypto/proc.c crypto/algapi.c
crypto/Kconfig crypto/Makefile include/linux/init.h include/linux/module.h""".split()
STUBS = {"lz4k": "lz4k_mod_init4", "zsmalloc": "zs_init6",
         "lz4kd": "lz4kd_mod_init6", "zram": "zram_init6"}
SHOWN = ["lzo", "lzo-rle", "lz4", "lz4hc", "842", "zstd"]


def require_config(text):
    lines = text.splitlines()
    require([s for s in lines if re.search(r"\bCONFIG_ZRAM_WRITEBACK\b", s)] ==
            ["# CONFIG_ZRAM_WRITEBACK is not set"], "explicit ZRAM_WRITEBACK=n")
    flags = """SWAP ZRAM ZSMALLOC ZRAM_DEF_COMP_LZORLE ZRAM_MULTI_COMP PROC_FS
    CRYPTO_LZO CRYPTO_LZ4 CRYPTO_LZ4HC CRYPTO_842 CRYPTO_ZSTD CRYPTO_LZ4K CRYPTO_LZ4KD""".split()
    for part in [*(name + "=y" for name in flags), "HZ=250", "ZSMALLOC_CHAIN_SIZE=8",
                 'ZRAM_DEF_COMP="lzo-rle"']:
        require(lines.count("CONFIG_" + part) == 1, part)


def display_probe(data):
    require(sha(data) == ZCOMP, "only the reviewed zcomp.c is permitted")
    text = data.decode()
    code = r'''
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#define PAGE_SIZE 4096
#define IS_ENABLED(config) 1
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
#define scnprintf snprintf
static int crypto_has_comp(const char *n, int type, int mask) {
    return type == 0 && mask == 0 && (!strcmp(n,"lz4k") || !strcmp(n,"lz4kd")
            || !strcmp(n,"lz4") || !strcmp(n,"lzo-rle"));
}
'''
    # All five guards are enabled in the input config. Each result fits in one page.
    code += text[text.index("static const char * const backends"):text.index("static void zcomp_strm_free")]
    code += text[text.index("bool zcomp_available_algorithm"):text.index("struct zcomp_strm *zcomp_stream_get")]
    code += r'''
int main(int argc, char **argv) {
    for (int i=1; i<argc; ++i) {
        char buf[PAGE_SIZE];
        ssize_t n = zcomp_available_show(argv[i], buf);
        if (n <= 0 || n >= PAGE_SIZE || n != (ssize_t)strlen(buf)) return 1;
        printf("%d %s", zcomp_available_algorithm(argv[i]), buf);
    }
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / "probe"
        subprocess.run(["cc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Wno-sign-compare",
                        "-Werror", "-x", "c", "-", "-o", str(exe)], input=code.encode(), check=True)
        args = ["lzo-rle", "lz4", "lz4k", "lz4kd", "unregistered"]
        lines = subprocess.check_output([exe, *args], text=True).splitlines()
    found = {}
    for arg, line in zip(args, lines, strict=True):
        ok, *shown = line.split()
        expected = ["[" + x + "]" if x == arg else x for x in SHOWN]
        if arg in ("lz4k", "lz4kd"):
            expected.append("[" + arg + "]")
        require(ok == str(int(arg != "unregistered")) and shown == expected, arg)
        found[arg] = dict(mock_available=bool(int(ok)), shown=shown)
    return found


def inspect(btf):
    parsed = BTF(btf)
    funcs = {name for kind, name in parsed.ids if kind == 12}
    stubs = {}
    for mod, suffix in STUBS.items():
        matches = [f for f in funcs if f.startswith("__initstub__kmod_" + mod + "__")
                   and f.endswith("_" + suffix)]
        require(len(matches) == 1, mod)
        stubs[mod] = matches[0]
    layouts = {}
    for name in ("zram", "zram_stats", "zcomp", "lz4k_ctx", "lz4kd_ctx"):
        tid, = parsed.ids[4, name]
        _, _, size, members = parsed.types[tid]
        fields = [m[0] for m in members]
        forbidden = {"bd_count", "bd_reads", "bd_writes", "backing_dev", "wb_limit_lock",
                     "wb_limit_enable", "bd_wb_limit", "bdev", "bitmap", "nr_pages"}
        require(not forbidden.intersection(fields), name)
        layouts[name] = dict(id=tid, bytes=size, fields=fields)
    needed = """comp_algorithm_show recomp_algorithm_show mm_stat_show zram_add
    zcomp_available_show zcomp_available_algorithm lz4k_compress_crypto lz4k_decompress_crypto
    lz4kd_compress_crypto lz4kd_decompress_crypto""".split()
    absent = "backing_dev_store backing_dev_show bd_stat_show writeback_store writeback_limit_store".split()
    require(funcs.issuperset(needed) and not funcs.intersection(absent), "BTF functions")
    return dict(sha256=sha256(btf).hexdigest(), init_stubs=stubs, layouts=layouts,
                functions_found=needed, functions_not_found=absent)


def check(artifact, tree):
    evidence = artifact / "production-evidence"
    config = (artifact / "kout/.config").read_bytes()
    require(config == (artifact / "resolved-kernel.config").read_bytes()
            == (evidence / "embedded.config").read_bytes(), "IKCONFIG")
    require_config(config.decode())
    with gzip.open(evidence / "prepared-files.jsonl.gz") as f:
        manifest = {s: h for mode, h, s in map(json.loads, f)}
    inputs = {n: sha((tree / n).read_bytes()) for n in SOURCES}
    require(all(manifest[n] == h for n, h in inputs.items()), "source identity")
    modules = (artifact / "kout/modules.builtin").read_text().splitlines()
    paths = ["kernel/" + s + ".ko" for s in
             ("mm/zsmalloc", "crypto/lz4k", "crypto/lz4kd", "drivers/block/zram/zram")]
    require(all(modules.count(p) == 1 for p in paths), "builtin")
    return dict(config_sha256=sha(config), source_sha256=inputs, builtin=paths,
                btf=inspect((artifact / "experiment-evidence/vmlinux.btf").read_bytes()),
                host_display=display_probe((tree / "drivers/block/zram/zcomp.c").read_bytes()),
                runtime_provider=None, runtime_writeback=None, runtime_crypto=None, runtime_swap=None)


if __name__ == "__main__":
    print(json.dumps(check(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
