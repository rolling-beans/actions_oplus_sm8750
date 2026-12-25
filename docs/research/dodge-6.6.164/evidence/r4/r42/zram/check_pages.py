#!/usr/bin/env python3
"""Check archived codec controls and optionally compare the model to the pinned C allocator."""
import json
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile

import probe
from probe import HERE, need, sha


def read(name):
    return json.loads((HERE / name).read_bytes())


def check():
    ref = read("../../../r3/r35/zram.json")
    choices = read("choices.json")
    need(choices["input_sha256"] == ref["config_sha256"] and
         choices["kconfig_sha256"] == ref["source_sha256"]["drivers/block/zram/Kconfig"], "input")
    import choices as kcfg
    fixed = choices["compared_options"]
    need(fixed == {"CONFIG_" + k: {"ZRAM_WRITEBACK": "n", "ZSMALLOC_CHAIN_SIZE": "8"}.get(k, "y")
                   for k in kcfg.FIXED}, "profile")
    need(set(choices["attempts"]) == set(kcfg.NAMES), "attempts")
    for option, name in kcfg.NAMES.items():
        changes = {}
        if name and name != "lzo-rle":
            changes = {kcfg.CHOICE: ['"lzo-rle"', json.dumps(name)],
                       kcfg.CHOICE + "_LZORLE": ["y", "n"], kcfg.CHOICE + "_" + option: ["n", "y"]}
        need(choices["attempts"][option] == dict(local_delta=changes, resolved=name or "lzo-rle",
                                               exists=name is not None), option)
    data = read("pages.json")
    need(data["metadata"]["pagesize"] == 4096 and data["metadata"]["passes"] == 7 and
         data["metadata"]["raw_threshold"] == 3625, "protocol")
    sources = data["source_sha256"]
    need(len(sources) == 95, "source count")
    for path in ("mm/zsmalloc.c", "drivers/block/zram/zcomp.c", "drivers/block/zram/zram_drv.c"):
        need(sources[path] == ref["source_sha256"][path], path)
    samples = data["samples"]
    sizes = dict.fromkeys(("sparse", "boundary", "random", "same"), 512)
    sizes.update({"vmlinux.btf": 1738, "vmlinux.symvers": 266,
                  "manifest.jsonl": 2426, "manifest.gz": 992})
    need(set(samples) == set(sizes), "sets")
    for family, n in sizes.items():
        sample = samples[family]
        need(sample["pages"] == n and sample["same"] == (n if family == "same" else 0), family)
        if family == "same":
            need("codecs" not in sample, family)
            continue
        need(set(sample["codecs"]) == set(probe.NAMES), "codec set")
        for codec, row in sample["codecs"].items():
            for kind in ("compress_ns", "read_ns"):
                mid, lo, hi = row[kind]
                need(0 < lo <= mid <= hi, codec)
            raw = row["raw_pages"]
            need(raw * 4096 <= row["payload"] <= raw * 4096 + (n - raw) * 3624, "payload")
            need(row["payload"] * 16 <= row["pool_16x_pages"] * 4096 <=
                 row["modeled_pool_pages"] * 65536, "packing")
            if family == "random":
                need(raw == n and row["modeled_pool_pages"] == n and
                     row["lengths_sha256"] == sha(struct.pack("<H", 4096) * n), "raw")
            elif family == "boundary":
                need(0 < raw < n, "transition")
            elif family == "manifest.gz":
                need(raw == n - 1 and row["modeled_pool_pages"] > n, "compressed file")
            else:
                need(raw == 0, "compressible")
    need(probe.packing([3624] * 9)["modeled_pool_pages"] == 8 and
         probe.packing([3624] * 10)["modeled_pool_pages"] == 16, "class ends")
    print("OK archived results: 8 attempts, 49 codec/sample pairs, same-page bypass")


def compare(replay):
    def stable(record):
        for sample in record["samples"].values():
            for value in sample.get("codecs", {}).values():
                for key in ("compress_ns", "read_ns"):
                    value.pop(key)
        record["metadata"].pop("compiler")
        return record

    need(stable(json.loads(replay.read_bytes())) == stable(read("pages.json")), "codec repeat")
    print("OK repeated lengths and storage model (timings excluded)")


def crosscheck(kernel):
    raw = (kernel / "mm/zsmalloc.c").read_bytes()
    need(sha(raw) == "bcac47ba016872316cc99256d6119bf4a98e06c622c124111320960874c89358", "allocator")
    lines = raw.decode().splitlines(True)

    def fragment(a, b):
        return "".join(lines[a-1:b])

    # Exact constants, index lookup, can_merge, chain calculation and create_pool loop.
    # Omit list setup, debugging and locks. No kernel module or device access.
    src = r"""
#include <limits.h>
#include <stdio.h>
#include <stdbool.h>
#include <stdlib.h>
#define CONFIG_ZSMALLOC_CHAIN_SIZE 8
#define BITS_PER_LONG 64
#define MAX_PHYSMEM_BITS 48
#define PAGE_SHIFT 12
#define PAGE_SIZE (1 << PAGE_SHIFT)
#define _AC(x,s) ((unsigned long)(x))
#define MAX(a,b) ((a) > (b) ? (a) : (b))
#define DIV_ROUND_UP(a,b) (((a) + (b) - 1) / (b))
#define min_t(t,a,b) ((t)(a) < (t)(b) ? (t)(a) : (t)(b))
#define likely(x) (x)
#define is_power_of_2(x) (!((x) & ((x)-1)))
#define kzalloc(n,f) calloc(1,n)
""" + fragment(75, 146) + r"""
_Static_assert(sizeof(unsigned long) == 8 && ZS_SIZE_CLASSES == 255, "layout");
struct size_class { int size, index, pages_per_zspage, objs_per_zspage; };
struct zs_pool { struct size_class *size_class[ZS_SIZE_CLASSES]; };
static size_t huge_class_size;
""" + fragment(509, 523) + fragment(1137, 1145) + fragment(2149, 2168) + r"""
int main(void) {
    int i;
    struct size_class *prev_class = NULL;
    struct zs_pool data = {0}, *pool = &data;
""" + fragment(2205, 2263) + fragment(2271, 2272) + r"""
    printf("%zu\n", huge_class_size);
    for (i = 1; i <= PAGE_SIZE; ++i) {
        struct size_class *c = lookup_size_class(pool, i);
        printf("%d %d %d\n", c->size, c->pages_per_zspage, c->objs_per_zspage);
    }
    return 0;
err:
    return 1;
}
"""
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / "classes"
        sp.run(["gcc", "-std=gnu11", "-O2", "-x", "c", "-", "-o", exe], input=src, text=True, check=True)
        head, *entries = sp.check_output([exe], text=True).splitlines()
    need(int(head) == 3625 and len(entries) == 4096, "C threshold or table")
    for length, line in enumerate(entries, 1):
        key = min(4096, max(32, ((length + 8 + 15) // 16) * 16))
        need(tuple(map(int, line.split())) == probe.CLASSES[key], f"length {length}")
    print("OK pinned C: all 4096 lengths, threshold", head, "distinct classes", len(set(entries)))


if __name__ == "__main__":
    check()
    if len(sys.argv) > 1:
        crosscheck(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        compare(Path(sys.argv[2]))
