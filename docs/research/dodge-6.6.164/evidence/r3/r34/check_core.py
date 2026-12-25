#!/usr/bin/env python3
"""Check only byte-offset relocations of the shapes present in dodge #37."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from bpf37 import BASE, BTF, inspect, require, sha


def field_info(b, tid):
    k, name, size, _ = b.types[b.unqual(tid)]
    require(k in (1, 2, 4), 'unexpected field type')
    return [k, name, 8 if k == 2 else size]


def flatten(b, tid, depth=0):
    require(depth < 16, 'nested anonymous field')
    k, _, _, members = b.types[b.unqual(tid)]
    require(k in (4, 5), 'non-composite type')
    for name, ref, offset, width in members:
        if name:
            yield name, offset, width, ref
        else:
            for n, off, w, t in flatten(b, ref, depth+1):
                yield n, offset+off, w, t


def check_field(local, tid, access, targets):
    root, *path = map(int, access.split(':'))
    kind, name = local.types[tid][:2]
    require(root == 0 and kind == 4 and name and path, 'CO-RE root')
    names = []
    for idx in path:
        field, ref, off, width = local.types[tid][3][idx]
        if field:
            names.append(field)
        tid = local.unqual(ref)
    require(len(names) == 1 and not width, 'CO-RE leaf')
    shape = field_info(local, tid)
    offsets, ids = [], []
    for base in targets:
        # Repeated root types are common. Require agreement across *every* matching
        # definition, including any CO-RE flavor, never take the first by ID.
        candidates = sorted(i for (k, n), group in base.ids.items()
                            if k == kind and re.sub(r'(?<=[^_])___[^_].*$', '', n) == name
                            for i in group)
        require(candidates, f'{name} missing')
        ids.append(candidates)
        seen = set()
        for candidate in candidates:
            hits = [(o, w, t) for f, o, w, t in flatten(base, candidate) if f == names[0]]
            require(len(hits) == 1, f'{name}.{names[0]} missing or ambiguous')
            off, w, t = hits[0]
            require(not w and off % 8 == 0 and field_info(base, t) == shape,
                    f'{name}.{names[0]} shape {shape} vs {field_info(base, t)}')
            seen.add(off//8)
        require(len(seen) == 1, f'{name}.{names[0]} conflicting offsets')
        offsets.append(seen.pop())
    return name+'.'+names[0], dict(shape=shape, root_ids=ids, byte_offset=offsets)


def compare(paths, bases):
    items, fields = {}, {}
    for p in paths:
        obj, local, records = inspect(p.read_bytes())
        require(p.name not in items, 'object basename collision')
        items[p.name] = obj
        names = Counter()
        for sec, pc, tid, access, kind in records:
            require(kind == 0, 'unexpected relocation kind')
            key, result = check_field(local, tid, access, bases)
            require(fields.setdefault(key, result) == result, 'inconsistent field')
            names[key] += 1
        obj['fields'] = dict(names)
        for binding, kind, name in obj['extern'].values():
            require((binding, kind, name) == (2, 0, ''), 'typed or strong extern')
    require(len(items) == 16, 'inventory')
    attach = [b.ids[12, 'bpf_iter_dmabuf'] for b in bases]
    require(all(len(ids) == 1 for ids in attach), 'iter/dmabuf target')
    return dict(order=['37', '351'], bases=BASE, objects=items, fields=fields,
                bpf_iter_dmabuf_id=[ids[0] for ids in attach])


def run(root, stock, trial):
    data = [p.read_bytes() for p in (stock, trial)]
    require(list(map(sha, data)) == BASE, 'vmlinux BTF digest')
    paths = sorted(p for p in root.glob('*/*') if p.suffix in ('.bpf', '.o'))
    return compare(paths, list(map(BTF, data)))


if __name__ == '__main__':
    print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True, indent=2))
