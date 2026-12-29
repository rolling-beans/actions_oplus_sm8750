"""Check linked zRAM types and functions against the boot-tested layout."""
from collections import defaultdict
from hashlib import sha256
from struct import unpack_from


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def string(data, pos):
    return data[pos:data.index(b'\0', pos)].decode()


class BTF:
    def __init__(self, data):
        magic, ver, flags, h, start, size, pos, n = unpack_from('<HBBIIIII', data)
        require((magic, ver, flags) == (0xeb9f, 1, 0) and h+pos+n == len(data), 'BTF')
        self.strings = data[h+pos:]
        self.types = [(0, '', 0, [])]
        self.ids = defaultdict(list)
        p, end = h+start, h+start+size
        while p < end:
            name, info, val = unpack_from('<III', data, p)
            p += 12
            k, count, flag = info >> 24 & 31, info & 65535, info >> 31
            require(1 <= k <= 19, 'BTF kind')
            members = []
            if k in (4, 5):
                for i in range(count):
                    field, t, bits = unpack_from('<III', data, p+12*i)
                    members.append((self.s(field), t, bits & 0xffffff if flag else bits,
                                    bits >> 24 if flag else 0))
            if k == 3:
                members.append(unpack_from('<III', data, p))
            p += {1: 4, 3: 12, 14: 4, 17: 4}.get(k, 0)
            p += count*{4: 12, 5: 12, 6: 8, 13: 8, 15: 12, 19: 12}.get(k, 0)
            name = self.s(name)
            if name:
                self.ids[k, name].append(len(self.types))
            self.types.append((k, name, val, members))
        require(p == end, 'BTF size')

    def s(self, pos):
        return string(self.strings, pos)


STUBS = {"lz4k": "lz4k_mod_init4", "zsmalloc": "zs_init6",
         "lz4kd": "lz4kd_mod_init6", "zram": "zram_init6"}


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
        layouts[name] = dict(bytes=size, fields=fields, offsets=[m[2] for m in members])
    needed = """comp_algorithm_show recomp_algorithm_show mm_stat_show zram_add
    zcomp_available_show zcomp_available_algorithm lz4k_compress_crypto lz4k_decompress_crypto
    lz4kd_compress_crypto lz4kd_decompress_crypto""".split()
    absent = "backing_dev_store backing_dev_show bd_stat_show writeback_store writeback_limit_store".split()
    require(funcs.issuperset(needed) and not funcs.intersection(absent), "BTF functions")
    return dict(sha256=sha256(btf).hexdigest(), init_stubs=stubs, layouts=layouts,
                functions_found=needed, functions_not_found=absent)
