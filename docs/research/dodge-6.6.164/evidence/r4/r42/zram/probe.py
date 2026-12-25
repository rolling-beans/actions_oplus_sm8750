#!/usr/bin/env python3
"""Measure page storage, not system RAM consumption. Inputs are synthetic or open build metadata."""
from collections import Counter
import gzip
from hashlib import sha256, shake_256
import json
from pathlib import Path
import platform
import statistics
import struct
import subprocess as sp
import sys
import tempfile

P = 4096
NAMES = "lzo-rle lzo lz4 lz4k lz4kd zstd-1 lz4hc-9".split()
HERE = Path(__file__).resolve().parent


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return sha256(data).hexdigest()


def classes():
    # zsmalloc.c with 64-bit handles, 48 PA bits, CLASS_BITS=8, chain_size=8.
    # Minimize absolute waste. Keep the first chain on ties. Merge adjacent
    # identical shapes into the larger size class, as in zs_create_pool().
    by_size, last, limit = {}, None, None
    for size in range(P, 31, -16):
        chain = min(range(1, 9), key=lambda n: P * n % size)
        objects = P * chain // size
        if limit is None and chain != 1 and objects != 1:
            limit = size - 7
        if last is None or last[1:] != (chain, objects):
            last = (size, chain, objects)
        by_size[size] = last
    need(limit == 3625 and by_size[3632][1:] == (8, 9), "class model")
    return by_size


CLASSES = classes()


def packing(lengths):
    # Fresh pool, densely filled, no evictions, handles kept inside compressed
    # objects. Uniform pages are filtered upstream. No table or per-CPU costs.
    need(all(0 < n < 3625 or n == P for n in lengths), "unclassified page")
    counts = Counter(CLASSES[max(32, (n + 8 + 15) // 16 * 16)] for n in lengths if n < P)
    raw = lengths.count(P)
    pages = raw + sum(chain * ((n + per - 1) // per) for (_, chain, per), n in counts.items())
    pooled = 16*raw + sum(chain * ((16*n + per - 1) // per) for (_, chain, per), n in counts.items())
    return dict(payload=sum(lengths), raw_pages=raw, modeled_pool_pages=pages, pool_16x_pages=pooled)


def data_sets(diag):
    for name in ("experiment-evidence/vmlinux.btf", "kout/vmlinux.symvers"):
        raw = (diag / name).read_bytes()
        yield Path(name).name, raw.ljust((len(raw)+P-1)//P*P, b"\0")
    # One and the same open build manifest, before and after gzip.
    archive = (diag / "production-evidence/prepared-files.jsonl.gz").read_bytes()
    for name, raw in (("manifest.jsonl", gzip.decompress(archive)), ("manifest.gz", archive)):
        yield name, raw.ljust((len(raw)+P-1)//P*P, b"\0")
    # Deterministic controls, not user data. Do not mix them into one score.
    for family in ("sparse", "boundary", "random", "same"):
        blocks = []
        for i in range(512):
            data = shake_256(f"R4.2-{family}-{i}".encode()).digest(P)
            if family == "sparse":
                # 8-byte values in ~1/8 of words. Independent mask, no fixed stride.
                mask = shake_256(b"mask" + data[:8]).digest(P//8)
                data = b"".join(data[j*8:j*8+8] if v < 32 else bytes(8)
                                for j, v in enumerate(mask))
            elif family == "boundary":
                data = data[:2816 + 2*i].ljust(P, b"\0")
            elif family == "same":
                data = data[:8] * (P//8)
            blocks.append(data)
        yield family, b"".join(blocks)


def measure(exe, raw):
    need(len(raw) % P == 0, "alignment")
    blocks = [raw[i:i+P] for i in range(0, len(raw), P)]
    sample = [p for p in blocks if p[:8]*(P//8) != p]
    n = len(sample)
    result = dict(sha256=sha(raw), pages=len(blocks), same=len(blocks)-n)
    if not n:
        return result
    binary = sp.check_output([exe, str(n)], input=b"".join(sample))
    row = struct.Struct("<3Q" + str(n) + "H")
    groups = {name: [] for name in NAMES}
    for c, enc, dec, *lengths in row.iter_unpack(binary):
        groups[NAMES[c]].append((enc, dec, lengths))
    result["codecs"] = {}
    for name, runs in groups.items():
        lengths = runs[0][2]
        need(len(runs) == 7 and all(sizes == lengths for _, _, sizes in runs), "unstable lengths")
        cost = [[round(statistics.median(col)/n), round(min(col)/n), round(max(col)/n)]
                for col in zip(*[x[:2] for x in runs])]
        result["codecs"][name] = dict(packing(lengths),
             lengths_sha256=sha(struct.pack("<" + str(n) + "H", *lengths)),
             compress_ns=cost[0], read_ns=cost[1])
    return result


def build(k, diag, stubs, scripts, work):
    sys.path.insert(0, str(scripts))
    import lz4_r2
    idx = json.loads((HERE.parents[2] / "r3/r35/ci.json").read_bytes())["artifact"]["entries"]
    for name in ("experiment-evidence/vmlinux.btf", "kout/vmlinux.symvers",
                 "production-evidence/prepared-files.jsonl.gz"):
        need(sha((diag / name).read_bytes()) == idx[name]["sha256"], name)
    with gzip.open(diag / "production-evidence/prepared-files.jsonl.gz") as f:
        manifest = {n: h for mode, h, n in map(json.loads, f)}
    entries = {}
    for folder in ("lib/lzo", "lib/lz4", "lib/lz4k", "lib/lz4kd", "lib/zstd", "include/linux", "crypto"):
        for path in (k / folder).rglob("*"):
            if path.suffix not in (".c", ".h", ".S"):
                continue
            if not folder.startswith("lib/") and not path.stem.startswith(("lz4", "lzo", "zstd")):
                continue
            name = path.relative_to(k).as_posix()
            entries[name] = sha(path.read_bytes())
    for name in ("mm/zsmalloc.c", "drivers/block/zram/zcomp.c", "drivers/block/zram/zram_drv.c"):
        entries[name] = sha((k/name).read_bytes())
    need(all(manifest[n] == h for n,h in entries.items()), "sources vs #352")
    # Upstream test headers at 916e8e70 plus the workflow's Android 6.6 unaligned.h alias.
    host_headers = {p.relative_to(stubs).as_posix(): sha(p.read_bytes())
                    for p in stubs.rglob("*") if p.is_file()}
    need(sha(json.dumps(host_headers, sort_keys=True).encode()) ==
         "ec58c3ed19af66704feb578519bbe4f6dcfc3422a3795fffba1fdc6bd4363ccc", "unexpected test headers")
    for n in entries:
        path = work / n
        path.parent.mkdir(parents=True, exist_ok=True)
        data = (k/n).read_bytes()
        need(sha(data) == entries[n], "source changed")
        path.write_bytes(data)
    # Keep upstream compatibility headers separate from host stand-ins for LZO and LZ4.
    for f in ("linux/types.h", "linux/string.h", "linux/module.h", "linux/stddef.h",
              "linux/kernel.h", "asm/unaligned.h"):
        h = work/"compat"/f
        h.parent.mkdir(parents=True, exist_ok=True)
        h.touch()
    cc = ["gcc", "-std=gnu11", "-O2", "-fno-strict-aliasing", "-Werror=implicit-function-declaration"]
    def compile_group(args):
        sp.run(cc + ["-c"] + list(map(str, args)), cwd=work, check=True)
    compile_group(["-D__KERNEL__", "-Icompat", "-Iinclude", "-include", HERE/"shim.h",
                   "lib/lzo/lzo1x_compress_safe.c", "lib/lzo/lzo1x_decompress_safe.c",
                   *[f"lib/{n}/{n}_{role}.c" for n in ("lz4k","lz4kd") for role in ("encode","decode")]])
    lz4_r2.host_headers(work/"lz4host")
    compile_group(["-DLZ4_FREESTANDING=1", "-DLZ4_FAST_DEC_LOOP=1", "-Ilz4host",
                   "lib/lz4/lz4.c", "lib/lz4/lz4hc.c", scripts/"lz4_host_alloc.c"])
    flags = ["-Iinclude", "-Ilib/zstd", "-I"+str(stubs), "-DNDEBUG", "-Wno-deprecated-declarations",
             "-DZSTD_ASAN_DONT_POISON_WORKSPACE"]
    compile_group([*flags, *sorted((work/"lib/zstd").rglob("*.c")), HERE/"pages.c"])
    exe = work/"pages"
    sp.run(["gcc", *sorted(work.glob("*.o")), "-o", exe], cwd=work, check=True)
    return exe, entries


def main(kernel, diag, stubs, scripts):
    need(sys.byteorder == "little" and platform.machine() == "x86_64", "host model")
    with tempfile.TemporaryDirectory() as tmp:
        exe, sources = build(kernel, diag, stubs, scripts, Path(tmp))
        sets = {n: measure(exe, data) for n, data in data_sets(diag)}
        meta = dict(machine=platform.machine(), compiler=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                    pagesize=P, raw_threshold=3625, passes=7, cpu_ns="per nonuniform page, median/min/max")
        print(json.dumps(dict(metadata=meta, source_sha256=sources, samples=sets), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
