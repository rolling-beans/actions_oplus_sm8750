#!/usr/bin/env python3
"""Read pinned firmware and an optional user-supplied FDT. Requires libfdt 1.7.2 and adjacent R4.24, R4.26 and R4.29 scripts.
Usage: python3 -B audit.py ROM_DIR aop_config_b.img [older.dtb]
"""
import sys, hashlib, ctypes, json, struct, runpy
from pathlib import Path
from collections import defaultdict
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
r4 = Path(__file__).resolve().parents[1]
dt = runpy.run_path(str(r4 / 'r424' / 'compare.py'))
fw = runpy.run_path(str(r4 / 'r429' / 'firmware.py'))
pins = runpy.run_path(str(r4 / 'r426' / 'compare_factory.py'))['PINS']['crdroid']
st, u = dt['st'], dt['u']


def flatten(root):
    def checked(filename):
        b = dt['read'](root / filename)
        assert hashlib.sha256(b).hexdigest() == pins[filename]
        return b

    v, d = checked('vendor_boot.img'), checked('dtbo.img')
    trees = dict(dt['parts'](d, v))
    assert len(trees) == 19
    assert struct.unpack_from('>III', d, 12) == (32, 6, 32)
    assert struct.unpack_from('<8sII', v) == (b'VNDRBOOT', 4, 4096)
    align = lambda n: (n + 4095) & ~4095
    start = align(struct.unpack_from('<I', v, 2096)[0]) + align(struct.unpack_from('<I', v, 24)[0])
    for i in range(3):
        length = struct.unpack_from('>I', v, start + 4)[0]
        if i < 2:
            start += length
    base = v[start:start + length]
    assert dt['parse'](base) == trees['b2']
    profiles = [dt['profile'](trees['o'+str(i)]) for i in range(6)]
    assert [i for i, p in enumerate(profiles) if 23821 in p['project'] and 40 in p['hw']] == [2]
    lib = ctypes.CDLL('libfdt.so.1')
    for i in [2, 0, 1, 3, 4, 5]:
        size, off = struct.unpack_from('>II', d, 32 + 32*i)
        ov = ctypes.create_string_buffer(d[off:off+size])
        out = ctypes.create_string_buffer(8 << 20)
        assert lib.fdt_open_into(base, out, len(out)) == 0
        assert lib.fdt_overlay_apply(out, ov) == 0
        assert lib.fdt_pack(out) == 0
        length = struct.unpack_from('>I', out, 4)[0]
        yield i, dt['parse'](out[:length])


def profile(t, group):
    # Evaluate declared edges, not runtime availability. Count properties, not devices.
    def available(p):
        while p:
            if st(t[p].get('status', b'okay')) not in ('ok', 'okay'):
                return False
            p = p.rsplit('/', 1)[0]
        return True

    handles = {}
    regulators = {}
    for p, r in t.items():
        ph = r.get('phandle')
        if ph:
            assert len(ph) == 4 and ph not in handles
            handles[ph] = p
        if 'regulator-name' in r:
            name = st(t.get(p.rsplit('/', 1)[0], {}).get('qcom,resource-name', b''))
            if name in group:
                assert name not in regulators
                regulators[name] = p
    assert group == set(regulators)
    reverse = {p: n for n, p in regulators.items()}
    counters = {name: dict(ocp=[], proxy=0, other=0, available=0) for name in sorted(group)}
    paths = defaultdict(list)
    for p, r in t.items():
        if p.startswith('/__'):
            continue
        for key, blob in r.items():
            if not key.endswith('-supply') or len(blob) != 4 or blob == bytes(4):
                continue
            name = reverse.get(handles.get(blob))
            if name is None:
                continue
            d = counters[name]
            paths[name].append((p, key, available(p)))
            if p.endswith('/regulator-ocp-notifier'):
                d['ocp'].append(key)
            elif key == 'proxy-supply':
                d['proxy'] += 1
            else:
                d['other'] += 1
                d['available'] += int(available(p))
    for k in range(1, 8):
        assert counters[f'ldok{k}']['ocp'] == [f'periph-ac{k}-supply']
        assert counters[f'ldom{k}']['ocp'] == [f'periph-c4{k-1}-supply']
    assert dt['n_supplies_zero'](t)
    for name in paths:
        paths[name].sort()
    digest = hashlib.sha256(json.dumps(paths, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return dict(counts=counters, links_sha256=digest, edges={(n, *v) for n, vs in paths.items() for v in vs}, radio={
        n: sorted((p.rsplit('/', 1)[-1], key, status) for p, key, status in paths[n]
                  if not p.endswith('/regulator-ocp-notifier')) for n in ('smpg3', 'ldof3')})


def main(root, aop, older=None):
    topology = fw['topology'](fw['checked'](aop, fw['AOP'], 524288))
    group = {'smpg3', *topology['smpg3_children']} | {f'ldo{g}{i}' for g in 'kmn' for i in range(1, 8)}
    rows = {str(i): profile(t, group) for i, t in flatten(root)}
    if older is not None:
        buf = dt['read'](older)
        rows['older'] = profile(dt['parse'](buf), group)
    sample = rows['2']
    diff = {}
    for i, row in rows.items():
        diff[i] = {n: d for n, d in row['counts'].items() if d != sample['counts'][n]}
    # Publish a label and property, never the older FDT or its device-specific fields.
    extra = {}
    for i, row in rows.items():
        assert not sample['edges'] - row['edges']
        additions = row['edges'] - sample['edges']
        if i in ('1', '4'):
            assert len(additions) == 1
            n, p, k, ok = additions.pop()
            assert (n, p.rsplit('/', 1)[-1], k, ok) == ('ldom7', 'qcom,ois@1', 'cam_vaf-supply', True)
            extra[i] = [n, 'qcom,ois@1', k]
        else:
            assert not additions
    print(json.dumps(dict(rom=pins, extra=extra, aop_sha256=fw['AOP'], smpg3_children=topology['smpg3_children'],
                          resources=len(group), indexed_board='2', counts=sample['counts'], radio=sample['radio'],
                          links={i: rows[i]['links_sha256'] for i in sorted(rows)}, count_deltas=diff), indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
