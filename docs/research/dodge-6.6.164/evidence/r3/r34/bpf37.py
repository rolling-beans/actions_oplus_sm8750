#!/usr/bin/env python3
"""Read ordinary little-endian ELF64 EM_BPF objects. No loader, syscalls or device."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

BASE = ["a44a4af253411946d25f0ac794f7787a98363775a9aaf6ff7b67c13f3e9d9431",
        "f1806356aae5fb78a37e29ff4d3d24f128e28bd45ac56a9ebd8e9a0398380a98"]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return sha256(data).hexdigest()


def string(data, pos):
    return data[pos:data.index(b'\0', pos)].decode()


def sections(data):
    header = unpack_from('<16sHHIQQQIHHHHHH', data)
    require(header[0][:6] == b'\x7fELF\x02\x01' and header[1:3] == (1, 247)
            and header[11] == 64, 'ELF identification')
    table = [unpack_from('<IIQQQQIIQQ', data, header[6]+64*i) for i in range(header[12])]
    names = table[header[13]][4]
    out, code, und = {}, [], {}
    for h in table:
        name = string(data, names+h[0])
        require(name not in out, 'duplicate ELF section')
        content = data[h[4]:h[4]+h[5]] if h[1] != 8 else b''
        require(h[1] == 8 or len(content) == h[5], 'ELF bounds')
        out[name] = content
        if h[2] & 4 and content:
            code.append(name)
        if h[1] == 2:
            require(h[9] == 24 and h[5] % 24 == 0, 'ELF symbol size')
            for i in range(0, h[5], 24):
                n, info, _, sec = unpack_from('<IBBH', content, i)
                if n and not sec:
                    und[string(data, table[h[6]][4]+n)] = info >> 4
    return out, code, und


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

    def unqual(self, tid):
        for _ in range(32):
            k, _, ref, _ = self.types[tid]
            if k not in (8, 9, 10, 11, 18):
                return tid
            tid = ref
        raise ValueError('type cycle')


def core(data, btf):
    if not data:
        return []
    magic, ver, flags, h = unpack_from('<HBBI', data)
    require((magic, ver, flags) == (0xeb9f, 1, 0) and 24 <= h <= len(data), 'ext')
    if h < 32:
        return []
    off, size = unpack_from('<II', data, 24)
    if not size:
        return []
    start, end = h+off, h+off+size
    stride, = unpack_from('<I', data, start)
    require(stride >= 16 and end <= len(data), 'CO-RE bounds')
    records = []
    p = start+4
    while p < end:
        sec, count = unpack_from('<II', data, p)
        p += 8
        for _ in range(count):
            pc, tid, access, kind = unpack_from('<IIII', data, p)
            records.append((btf.s(sec), pc, tid, btf.s(access), kind))
            p += stride
    require(p == end, 'CO-RE size')
    return records


def inspect(data):
    obj, code, undefined = sections(data)
    local = BTF(obj['.BTF'])
    records = core(obj.get('.BTF.ext'), local)
    for sec, pc, tid, access, kind in records:
        require(sec in code and pc % 8 == 0 and pc < len(obj[sec]), 'relocation position')
    extern = {}
    for name, binding in undefined.items():
        ids = local.ids[14, name]
        require(len(ids) == 1, 'unexpected external')
        ref = local.unqual(local.types[ids[0]][2])
        extern[name] = [binding, local.types[ref][0], local.types[ref][1]]
    if extern:
        require(local.ids[15, '.ksyms'] and not local.ids[15, '.kconfig'], 'extern section')
    calls = Counter()
    for sec in code:
        require(len(obj[sec]) % 8 == 0, 'BPF code size')
        for pc in range(0, len(obj[sec]), 8):
            op, regs, _, imm = unpack_from('<BBhi', obj[sec], pc)
            if op == 0x85:
                if regs >> 4 == 0:
                    calls[f'helper_{imm}'] += 1
                elif regs >> 4 == 1:
                    calls['local'] += 1
                else:
                    calls[f'other_src_{regs >> 4}'] += 1
    item = dict(calls=dict(calls), bytes=len(data), sha256=sha(data), btf_bytes=len(obj['.BTF']),
                ext_bytes=len(obj.get('.BTF.ext', b'')), code=code, extern=extern,
                critical=obj.get('critical', b'').rstrip(b'\0').decode(),
                records=len(records), kinds=dict(Counter(str(row[4]) for row in records)))
    return item, local, records


if __name__ == '__main__':
    for name in sys.argv[1:]:
        item, local, records = inspect(Path(name).read_bytes())
        print(name, item['kinds'], sorted(set((local.types[r[2]][:2], r[3]) for r in records)),
              item['extern'])
