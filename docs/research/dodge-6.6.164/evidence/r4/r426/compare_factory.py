#!/usr/bin/env python3
"""Offline check of the two known ROMs, four original files, no device access.
python3 -B compare_factory.py COLOROS_DIRECTORY CRDROID_DIRECTORY
Each directory contains dtbo.img and vendor_boot.img. Requires liblz4.
"""
import ctypes
import ctypes.util
import hashlib
import json
import mmap
from pathlib import Path
import runpy
import struct
import sys

if not __debug__:
    raise RuntimeError('Assertions are required')

# Use the FDT reader next to this report. Keep the R4.24 input pins intact.
dt = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'r424' / 'compare.py'))

PINS = {
    'coloros': {
        'dtbo.img': '90a71435d8ec6109e81fa91ae24b3de474c0481074b129c9a52441a6e60c5a14',
        'vendor_boot.img': '28c1f75b59ecf474d3c2569a48640a8784c9798bd9701e08b7e4788dd6e4af34',
    },
    'crdroid': {
        'dtbo.img': '6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d',
        'vendor_boot.img': '2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed',
    },
}


def ramdisk(p):
    # Both files are vendor_boot v4, a single platform ramdisk, legacy LZ4.
    with p.open('rb') as f:
        h = f.read(4096)
        assert struct.unpack_from('<8sII', h) == (b'VNDRBOOT', 4, 4096)
        size = struct.unpack_from('<I', h, 24)[0]
        assert struct.unpack_from('<III', h, 2112) == (108, 1, 108)
        payload = f.read(size)
        dtb_len = struct.unpack_from('<I', h, 2100)[0]
        f.seek(4096 + ((size + 4095) // 4096 + (dtb_len + 4095) // 4096) * 4096)
        assert struct.unpack('<III', f.read(12)) == (size, 0, 1)
    assert payload[:4] == b'\x02!L\x18'
    lib = ctypes.CDLL(ctypes.util.find_library('lz4'))
    decode = lib.LZ4_decompress_safe
    decode.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    decode.restype = ctypes.c_int
    buf = ctypes.create_string_buffer(8 * 1024 * 1024)
    data = bytearray()
    at = 4
    while at < size:
        ln, = struct.unpack_from('<I', payload, at)
        at += 4
        assert ln and at + ln <= size
        n = decode(payload[at:at+ln], buf, ln, len(buf))
        assert n > 0 and len(data) + n <= 256 * 1024 * 1024
        data.extend(buf[:n])
        at += ln
    assert at == size
    return data


def cpio(data):
    off = 0
    while off < len(data):
        if not data[off]:
            off += 1
            continue
        assert data[off:off+6] in (b'070701', b'070702'), (off, data[off:off+6])
        size = int(data[off+54:off+62],16)
        ns = int(data[off+94:off+102],16)
        off += 110
        assert 1 <= ns <= 4096 and data[off+ns-1] == 0
        name = data[off:off+ns-1].decode()
        off = (off + ns + 3) & ~3
        assert off + size <= len(data)
        yield name, bytes(data[off:off+size])
        off = (off + size + 3) & ~3

def warning(elf):
    """Match PREL32 entries of verbose arm64 __bug_table against the wait function."""
    off, = struct.unpack_from('<Q', elf, 40)
    step, count, stringid = struct.unpack_from('<HHH', elf, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', elf, off + i * step) for i in range(count)]

    def string(section, start):
        start += sections[section][4]
        return elf[start:elf.index(b'\0', start)].decode()

    def symbol(i):
        start = table[4] + i * 24
        name, _, _, ndx, value, size = struct.unpack_from('<IBBHQQ', elf, start)
        return string(table[6], name), ndx, value, size

    names = {string(stringid, row[0]): row for row in sections}
    table = names['.symtab']
    reloc = names['.rela__bug_table']
    bug = names['__bug_table']
    assert table[9] == reloc[9] == 24 and sections[reloc[7]] == bug
    assert sections[reloc[6]] == table
    funcs = [symbol(i) for i in range(table[5] // 24)]
    (_, target, base, size), = [s for s in funcs if s[0] == 'pmic_arb_wait_for_done']
    results = []
    for pos in range(reloc[4], reloc[4]+reloc[5], 24):
        where, info, addend = struct.unpack_from('<QQq', elf, pos)
        _, section, value, _ = funcs[info >> 32]
        addr = value + addend
        if section == target and base <= addr < base + size:
            assert info & 0xffffffff == 261 and where + 12 <= bug[5]
            word, = struct.unpack_from('<I', elf, sections[target][4] + addr)
            line, flags = struct.unpack_from('<HH', elf, bug[4] + where + 8)
            results.append((line, flags, word == (0xd4200000 | (0x800 << 5))))
    return results


def modules(path):
    expected = {
        'qcom-spmi-pmic': b'qcom,spmi-pmic',
        'spmi-pmic-arb': b'transaction failed',
        'rpmh-regulator': b'could not find RPMh address',
    }
    names = []
    items = {}
    count = 0
    for name, blob in cpio(ramdisk(path)):
        if name.endswith('.ko'):
            count += 1
        if name == 'lib/modules/modules.load':
            names = [Path(p).stem for p in blob.decode().splitlines() if p]
        key = Path(name).stem
        if name == 'lib/modules/' + key + '.ko' and key in expected:
            assert key not in items and expected[key] in blob
            items[key] = hashlib.sha256(blob).hexdigest()
            if key == 'spmi-pmic-arb':
                (line, flags, bug_brk), = warning(blob)
                assert line == 312 and flags & 1 and bug_brk
    assert set(items) == set(expected) <= set(names)
    return dict(ko_count=count, sha256=items, wait_warning_line=line,
                bug_flags=flags, arm64_bug_brk=bug_brk, all_in_modules_load=True)


def subtree(overlay, base):
    result = {}
    for idx, target, child in (
        (0, 'spmi_bus', 'qcom,pm8010@c'), (0, 'spmi_bus', 'qcom,pm8010@d'),
        (8, 'spmi_bus', 'qcom,pmd802x@4'), (1, 'thermal_zones', 'pm8010m_tz'),
        (1, 'thermal_zones', 'pm8010n_tz'), (9, 'thermal_zones', 'pmd802x_tz')
    ):
        frag = '/fragment@' + str(idx)
        assert (frag + ':target:0').encode() in overlay['/__fixups__'][target].split(b'\0')
        part = dt['under'](overlay, frag + '/__overlay__/' + child)
        assert part and dt['sym'](base)[target] in base
        result.update(part)
    assert len(result) == 30 and sum(map(len, result.values())) == 122
    return result


def inspect_pair(root, label):
    def checked(filename):
        p = root / filename
        if p.is_symlink() or not p.is_file():
            raise ValueError('Only regular image files are supported')
        with p.open('rb') as src:
            buf = mmap.mmap(src.fileno(), 0, access=mmap.ACCESS_READ)
        assert hashlib.sha256(buf).hexdigest() == PINS[label][filename]
        return buf

    with checked('dtbo.img') as d, checked('vendor_boot.img') as v:
        assert struct.unpack_from('>4I', d, 8) == (32, 32, 6, 32)
        trees = dict(dt['parts'](d, v))
    assert len(trees) == 19
    base = trees['b2']  # matched candidate, NOT a boot observation for ColorOS
    assert dt['u'](base['/']['qcom,msm-id']) == [16777834, 131072]
    assert dt['st'](base['/']['model']) == 'Qualcomm Technologies, Inc. Sun Alt. Thermal Profile v2 SoC'
    aliases = dt['sym'](base)
    assert len(dt['under'](base, aliases['spmi_bus'])) == 1
    variants = [dt['profile'](trees['o'+str(i)]) for i in range(6)]
    (idx,) = [i for i, row in enumerate(variants) if 23821 in row['project'] and 40 in row['hw']]
    n = trees['o' + str(idx)]
    selected = subtree(n, base)
    local = {p: n.get('/__local_fixups__' + p, {}) for p in selected}
    fixes = {key: set(vals.rstrip(b'\0').decode().split('\0'))
             for key, vals in n['/__fixups__'].items()}
    assert not any(ent.split(':')[0] in selected for entries in fixes.values() for ent in entries)
    rpmh = {}
    supplies = {}
    for family in 'MN':
        counts = []
        for i in range(1, 8):
            ref = f'L{i}{family}'
            rp = aliases[ref].rsplit('/', 1)[0]
            assert dt['st'](base[rp]['qcom,resource-name']) == 'ldo' + family.lower() + str(i)
            rpmh.update(dt['under'](base, rp))
            counts.append(sum(e.endswith('-supply:0') for e in fixes.get(ref, ())))
        supplies[family] = counts
    assert sum(supplies['M']) == 43 and sum(supplies['N']) == 0
    assert any(e.endswith('/regulator-ocp-notifier:periph-ac6-supply:0') for e in fixes['L6K'])
    displays = {}
    for side in ('primary', 'secondary'):
        suffix = '/qcom,dsi-display-' + side
        (path,) = [p for p in n if p.endswith(suffix) and not p.startswith('/__')]
        refs = {k for k in n[path] if k.endswith('-supply')}
        assert refs == {'tvdd-supply', 'vdd-supply', 'vci-supply', 'vddio-supply'}
        displays[side] = {}
        for prop in sorted(refs):
            (ref,) = [k for k, fixes_for_key in fixes.items() if path + ':' + prop + ':0' in fixes_for_key]
            resource = base[aliases[ref].rsplit('/', 1)[0]]['qcom,resource-name']
            displays[side][prop] = dt['st'](resource)
    report = dict(overlay_idx=idx, overlays_checked=len(variants), base_candidate=2,
                  direct_supply_counts=supplies, displays=displays, periph_d40_to_d46_zero=True,
                  modules=modules(root / 'vendor_boot.img'))
    return report, selected, local, rpmh


def main(factory, rom):
    a, selected, local, regulators = inspect_pair(factory, 'coloros')
    b, other, other_local, other_reg = inspect_pair(rom, 'crdroid')
    assert selected == other and local == other_local and regulators == other_reg
    assert a['displays'] == b['displays']
    print(json.dumps(dict(coloros=a, crdroid=b, equal_overlay_nodes=len(selected),
                          equal_overlay_properties=sum(map(len, selected.values())),
                          local_fixups_equal=True, equal_rpmh_nodes=len(regulators),
                          equal_rpmh_properties=sum(map(len, regulators.values()))), indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
