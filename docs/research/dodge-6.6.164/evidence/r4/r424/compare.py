#!/usr/bin/env python3
"""Read-only, offline. Verify stock #37 tables and compare projected PMIC nodes to a saved FDT.
Usage: python3 compare.py vendor_boot.img dtbo.img current.dtb [older.dtb ...]
No hardware access. Only the summary is intended for publication.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

if not __debug__:
    raise RuntimeError('This audit requires Python assertions')


def u(b):
    return list(struct.unpack('>' + str(len(b) // 4) + 'I', b)) if not len(b) % 4 else []


def st(b):
    return b.rstrip(b'\x00').replace(b'\x00', b',').decode('ascii', 'replace')


def parse(b):
    magic, size, off, so, mem, version, compat, cpuid, ns, nd = struct.unpack_from('>10I', b)
    assert magic == 0xd00dfeed and len(b) == size and (so + ns <= size) and (off + nd <= size)
    names = b[so:so + ns]
    p = off
    nodes = {}
    stack = []
    while p < off + nd:
        k = struct.unpack_from('>I', b, p)[0]
        p += 4
        if k == 1:
            end = b.index(b'\x00', p)
            nm = b[p:end].decode()
            p = end + 4 & ~3
            stack.append(nm)
            path = '/'.join(stack) or '/'
            assert path not in nodes
            nodes[path] = {}
        elif k == 2:
            stack.pop()
        elif k == 3:
            n, ix = struct.unpack_from('>II', b, p)
            p += 8
            name = names[ix:names.index(b'\x00', ix)].decode()
            nodes['/'.join(stack) or '/'][name] = b[p:p + n]
            p = p + n + 3 & ~3
        elif k == 4:
            continue
        elif k == 9:
            assert not stack
            return nodes
        else:
            raise ValueError(k)
    raise ValueError('incomplete FDT')


def parts(d, v):
    count = struct.unpack_from('>I', d, 16)[0]
    for i in range(count):
        n, pos = struct.unpack_from('>II', d, 32 + 32 * i)
        yield ('o' + str(i), parse(d[pos:pos + n]))
    base = struct.unpack_from('<I', v, 8)[0]
    page = struct.unpack_from('<I', v, 12)[0]
    hsize, length = struct.unpack_from('<II', v, 2096)
    align = lambda x: (x + page - 1) // page * page
    pos = align(hsize) + align(struct.unpack_from('<I', v, 24)[0])
    end = pos + length
    idx = 0
    assert base == 4 and page == 4096
    while pos < end:
        n = struct.unpack_from('>I', v, pos + 4)[0]
        yield ('b' + str(idx), parse(v[pos:pos + n]))
        pos += n
        idx += 1
    assert pos == end


def sym(n):
    return {k: st(x) for k, x in n.get('/__symbols__', {}).items()}


def target(path):
    return any((z in path.split('/') for z in ('qcom,pmd802x@4', 'qcom,pm8010@d', 'qcom,pm8010@c')))


def findrefs(n):
    handles = {u(n[p]['phandle'])[0]: k for k, p in sym(n).items() if target(p) and 'phandle' in n[p]}
    refs = []
    for p, r in n.items():
        if not p.startswith('/__local_fixups__/'):
            continue
        key = p[len('/__local_fixups__'):]
        for prop, indices in r.items():
            for ix in u(indices):
                ptr = struct.unpack_from('>I', n[key][prop], ix)[0]
                if ptr in handles:
                    refs.append((handles[ptr], key, prop, ix))
    return sorted(refs)


def under(n, path):
    return {p: r for p, r in n.items() if p == path or p.startswith(path + '/')}


def notifier(n):
    row, = (r for p, r in n.items() if p.endswith('/regulator-ocp-notifier')
            and not p.startswith('/__'))
    return row


def n_supplies_zero(n):
    return all(notifier(n).get(f'periph-d4{i}-supply') == bytes(4) for i in range(7))


def profile(n):
    sid = ['qcom,pm8010@c', 'qcom,pm8010@d', 'qcom,pmd802x@4']
    addr = [12, 13, 4]
    for part, i in zip(sid, addr):
        matches = [r for p, r in n.items() if p.endswith('/' + part) and (not p.startswith('/__'))]
        r, = matches
        assert st(r['compatible']) == 'qcom,spmi-pmic' and u(r['reg']) == [i, 0]
        assert 'status' not in r
    refs = findrefs(n)
    assert len(refs) == 3 and {a for a, p, k, i in refs} == {'pm8010m_tz', 'pm8010n_tz', 'pmd802x_tz'}
    assert all((k == 'thermal-sensors' and i == 0 for a, p, k, i in refs))
    assert n_supplies_zero(n)
    return dict(project=u(n['/']['oplus,project-id']), hw=u(n['/']['oplus,hw-id']),
                local_references=len(refs), spmi_04_0c_0d_declared=True,
                periph_d40_to_d46_zero=True)


def audit(v, d, l, older):
    assert hashlib.sha256(v).hexdigest() == '2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed'
    assert hashlib.sha256(d).hexdigest() == '6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d'
    assert struct.unpack_from('>8I', d) == (0xd7b7ab1e, 7276787, 32, 32, 6, 32, 4096, 0)
    trees = dict(parts(d, v))
    assert len(trees) == 19
    base, n = (trees['b2'], trees['o2'])
    variants = [profile(trees['o' + str(i)]) for i in range(6)]
    assert [i for i, r in enumerate(variants) if 23821 in r['project'] and 40 in r['hw']] == [2]
    for prop in ['model', 'compatible', 'qcom,board-id', 'qcom,msm-id']:
        assert n['/'][prop] == l['/'][prop], prop
    bus = sym(base)['spmi_bus']
    therm = sym(base)['thermal_zones']
    assert bus == '/soc/qcom,spmi@c42d000' and therm == '/soc/thermal-zones'
    assert len(under(base, bus)) == 1
    delta = max((u(r['phandle'])[0] for r in base.values() if 'phandle' in r))
    assert delta == 0x667
    checks = {}
    # Compare three SPMI subtrees and three thermal zones. Require no
    # external references within them. Resolve only declared local fixups.
    for idx, tag, children in [
        (0, 'spmi_bus', ['qcom,pm8010@c', 'qcom,pm8010@d']),
        (8, 'spmi_bus', ['qcom,pmd802x@4']),
        (1, 'thermal_zones', ['pm8010m_tz', 'pm8010n_tz']),
        (9, 'thermal_zones', ['pmd802x_tz']),
    ]:
        frag = '/fragment@' + str(idx)
        assert (frag + ':target:0').encode() in n['/__fixups__'][tag].split(b'\x00')
        for child in children:
            src = frag + '/__overlay__/' + child
            dst = sym(base)[tag] + '/' + child
            assert not any((
                ent.startswith((src + ':').encode()) or ent.startswith((src + '/').encode())
                for rs in n['/__fixups__'].values() for ent in rs.split(b'\x00')
            ))
            expected = {}
            for path, props in under(n, src).items():
                row = dict(props)
                for key in ('phandle', 'linux,phandle'):
                    if key in props:
                        row[key] = struct.pack('>I', u(props[key])[0] + delta)
                for key, offsets in n.get('/__local_fixups__' + path, {}).items():
                    tmp = bytearray(row[key])
                    for off in u(offsets):
                        value = struct.unpack_from('>I', tmp, off)[0]
                        struct.pack_into('>I', tmp, off, value + delta)
                    row[key] = bytes(tmp)
                expected[dst + path[len(src):]] = row
            assert expected and expected == under(l, dst), child
            checks[child] = dict(nodes=len(expected), properties=sum(map(len, expected.values())))
    cur = under(l, bus)
    assert n_supplies_zero(l)
    ocp = notifier(l)
    reg = {}
    for path, r in l.items():
        name = st(r.get('regulator-name', b''))
        if not (name.startswith(('pm8010n_l', 'pm8010m_l')) or name == 'pmr_nalojr_l6'):
            continue
        parent = l[path.rsplit('/', 1)[0]]
        ph = r.get('phandle')
        links = [
            (p, k) for p, row in l.items() for k, vv in row.items()
            if ph and vv == ph and k.endswith('-supply')
        ]
        assert name not in reg
        reg[name] = dict(resource=st(parent['qcom,resource-name']), supply_properties=len(links))
        if name.startswith('pm8010m_l'):
            assert ph and ocp[f'periph-c4{int(name[-1])-1}-supply'] == ph
        if name == 'pmr_nalojr_l6':
            assert links and any((
                p.endswith('/regulator-ocp-notifier') and k == 'periph-ac6-supply'
                for p, k in links
            ))
    assert len(reg) == 15
    return dict(
        board=dict(project=23821, pcb=40, dtb_idx=2, dtbo_idx=2),
        dtbs=len(trees) - 6,
        overlays=variants,
        phandle_delta=delta,
        overlay_equals_live=checks,
        spmi_nodes=len(cur),
        spmi_properties=sum(map(len, cur.values())),
        older_spmi_equal=[under(a, bus) == cur for a in older],
        references=findrefs(n),
        regulators=reg,
        notifier_live=dict(periph_d40_to_d46_zero=True, periph_c40_to_c46_match_m=True,
                           periph_ac6='pmr_nalojr_l6'),
        older_periph_d40_to_d46_zero=[n_supplies_zero(a) for a in older],
    )


def read(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError('regular files only')
    return path.read_bytes()

if __name__ == '__main__':
    v, d, l, *older = map(Path, sys.argv[1:])
    print(json.dumps(audit(read(v), read(d), parse(read(l)), [parse(read(x)) for x in older]), indent=2))
