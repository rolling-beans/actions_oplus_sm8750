#!/usr/bin/env python3
"""Replay and negative controls for the frozen R3.4 evidence. No archive required."""
import json
import lzma
from pathlib import Path
from struct import pack
import unittest

from bpf37 import BASE, core, sections
from check_core import check_field
from pm_check import HERE


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


class Facts(unittest.TestCase):
    def test_strict_scope(self):
        r = read('../r33/diagnostic-review')
        self.assertEqual((r['status'], r['release_allowed'], r['boot_tested']),
                         ('REVIEW_REQUIRED', False, False))
        self.assertEqual((r['runtime_provider'], r['runtime_writeback']), (None, None))
        self.assertEqual(len(r['diagnostic_checks']), 7)
        self.assertTrue(all(r['diagnostic_checks'].values()))
        self.assertEqual(len(r['strict']['strict_failed']), 5)
        self.assertEqual(r['run'], '51726044923')

    def test_recovery(self):
        old = read('../preboot/ota')
        meta = read('catalog')['metadata']
        self.assertEqual(meta['sha256'], old['payload_metadata_sha256'])
        self.assertEqual(meta['size'], old['metadata_bytes'])
        data = read('recovery')
        self.assertEqual(set(data), set('boot init_boot vendor_boot dtbo vbmeta vbmeta_vendor vbmeta_system'.split()))
        self.assertEqual(sum(r['ops'] for r in data.values()), 115)
        for k, r in data.items():
            ref = old['partitions'][k]
            self.assertTrue(ref['complete'])
            self.assertEqual([r['raw_sha256'], r['ops'], r['raw_size']],
                             [ref['sha256'], ref['operations'], ref['bytes']])

    def test_inventory(self):
        cat, b = read('catalog'), read('core37')
        self.assertEqual(sum(map(len, cat['slices'].values())), 31)
        files = {}
        for path, data in cat['files'].items():
            part, name = path.split(':')
            self.assertTrue(all(str(i) in cat['slices'][part] for i in data['chunks']))
            if name.endswith(('.bpf', '.o')):
                files[name[1:].replace('/', '__')] = data['sha256']
        for name, row in cat['nested'].items():
            if name.endswith('.o'):
                files[Path(name).name] = row['sha256']
        self.assertEqual(len(files), 16)
        self.assertEqual(files, {k: v['sha256'] for k, v in b['objects'].items()})
        self.assertEqual(cat['sources']['netbpfload.35rc'], cat['nested']['/etc/netbpfload.35rc'])

    def test_core(self):
        b, split = read('core37'), read('../r33/split-btf')
        self.assertEqual(b['bases'], BASE)
        self.assertEqual(BASE, [split[k]['sha256'] for k in ('stock', 'candidate')])
        self.assertEqual(b['bpf_iter_dmabuf_id'], [72541, 87588])
        self.assertEqual(len(b['fields']), 20)
        self.assertEqual({k.split('__')[-1]: o['records'] for k, o in b['objects'].items() if o['records']},
                         {'timeInState.bpf': 1, 'dmabufIter.bpf': 9, 'bpfLockContention.bpf': 22})
        for row in b['fields'].values():
            self.assertEqual(*row['byte_offset'])
            self.assertTrue(all(row['root_ids']))
        self.assertEqual(sum(len(x['extern']) for x in b['objects'].values()), 11)
        for x in b['objects'].values():
            self.assertEqual(x['records'], x['kinds'].get('0', 0))
            self.assertEqual(x['records'], sum(x['fields'].values()))
            self.assertNotIn('helper_167', x['calls'])
            self.assertFalse(any(k.startswith('other_src_') for k in x['calls']))
            for v in x['extern'].values():
                self.assertEqual(v, [2, 0, ''])

    def test_hook(self):
        with lzma.open(HERE.parents[2]/'kmi/tables.json.xz') as f:
            k = json.load(f)['13.2']
        users = [n for n, names in k['imports'].items() if '__tracepoint_android_vh_timer_calc_index' in names]
        self.assertEqual(users, ['qcom_cpu_vendor_hooks.ko'])
        self.assertIn(users[0], k['vendor_boot'])
        self.assertEqual(k['vendor_dlkm']['files'][users[0]], read('catalog')['sources']['timer.ko']['sha256'])

    def test_phase_and_release(self):
        d = read('pm')
        for h, earliest in [('plain', 126), ('qcom', 125)]:
            a, b = d['stock'][h], d['trial'][h]
            self.assertEqual(a['bucket_ticks_by_phase'], [None]*8)
            self.assertEqual(b['requested_ticks_by_phase'], [125]*8)
            self.assertEqual(sorted(b['bucket_ticks_by_phase']), list(range(earliest, earliest+8)))
            self.assertEqual(a['active_after_134_ticks'], [1]*8)
            self.assertEqual(b['active_after_134_ticks'], [0]*8)
            self.assertEqual(b['zero'], b['newline'])
            self.assertEqual(b['round'][0], 2)
            self.assertEqual(b['long'], a['long'])
            self.assertEqual(b['long_plain'][1], 500)
            self.assertEqual(a['long_plain'][1], 0)
            self.assertEqual(b['repeat'][1], 200)
            self.assertEqual(b['unlock'][1:4], [0, 0, 0])

    def test_alarm_edges(self):
        d = read('pm')
        for h in ('plain', 'qcom'):
            key = 'ns-2000000_ret-16/alarm'
            self.assertEqual(d['stock'][h][key][:2], [2000, 500])
            t = d['trial'][h]
            self.assertEqual(t[key][:2], [2**32-1, 2**62-2])
            self.assertGreater(t[key][1], t[key][2])
            self.assertEqual(t['late_alarm_at_bucket'][2:], [0, 1, 0])
            self.assertEqual(d['stock'][h]['late_alarm_at_bucket'][2:], [0, 0, 1])
            self.assertEqual(t['ns-1999999_ret-16/alarm'][3], 0)
            self.assertEqual(t['ns100000000_ret-16/alarm'][0], 101)
            self.assertEqual(t['ns0_ret0/alarm'][3], 0)
            self.assertEqual(t['ns2000000000_ret1/alarm'][3], 0)

    def test_isolation(self):
        d, variants = read('pm')['sources_37_351'], read('variants')
        self.assertEqual([(v['count'], v['opt']) for v in variants], [(34,24),(33,23),(33,23),(32,22)])
        for mask, item in enumerate(variants):
            for bit, name in enumerate(('kernel/power/wakelock.c', 'kernel/time/alarmtimer.c')):
                self.assertEqual(item['files'][name], d[name][0 if mask & (1 << bit) else 1])
            self.assertEqual(item['rows_checked'], 38)
        self.assertEqual(len(d), 23)
        self.assertEqual(sum(a != b for a, b in d.values()), 6)

    def test_hardware_subset(self):
        data = read('abi37')
        self.assertEqual(len(data), 62)
        self.assertEqual(sum(r['state'] == 'same' for r in data.values()), 52)
        self.assertEqual(sum(r['state'] == 'missing_definition' for r in data.values()), 5)
        self.assertEqual({name for name, row in data.items() if row['state'] == 'different'},
                         {'task_struct', 'sched_entity', 'wakelock', 'thermal_zone_device', 'thermal_governor'})
        self.assertEqual(data['task_struct']['sizes'], [[4800], [4800]])
        self.assertEqual(data['task_struct']['changed_union_members'],
                         {'3616': [None, ['sysvsem']], '3624': [None, ['sysvshm']]})

    def test_bad_elf(self):
        with self.assertRaises(ValueError):
            sections(bytes(64))

    def test_truncated_extension(self):
        data = pack('<HBB7I', 0xeb9f, 1, 0, 32, 0, 0, 0, 0, 0, 16) + pack('<I', 16)
        with self.assertRaisesRegex(ValueError, 'bounds'):
            core(data, None)

    def test_duplicate_roots(self):
        class Fixture:
            ids = {(4, 'sample'): [1, 2]}
            types = [None, (4, 'sample', 8, [('x', 3, 0, 0)]),
                     (4, 'sample', 8, [('x', 3, 0, 0)]), (1, 'int', 4, [])]

            @staticmethod
            def unqual(i):
                return i
        b = Fixture()
        self.assertEqual(check_field(b, 1, '0:0', [b])[1]['byte_offset'], [0])
        b.types[2][3][0] = ('x', 3, 32, 0)
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            check_field(b, 1, '0:0', [b])
        b.ids = {}
        with self.assertRaisesRegex(ValueError, 'missing'):
            check_field(b, 1, '0:0', [b])


if __name__ == '__main__':
    unittest.main()
