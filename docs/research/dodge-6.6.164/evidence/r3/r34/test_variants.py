#!/usr/bin/env python3
"""Read the pinned series. Only reverse patches in a fresh temporary directory."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
from pm_check import HERE, digest, need, run

SERIES = HERE.parents[5]/'patches/dodge-6.6.164/series.json'
TARGET = {
    'add_timeout_wakelocks_globally.patch': 'kernel/power/wakelock.c',
    'minimise_wakeup_time.patch': 'kernel/time/alarmtimer.c',
}
EXTRACT = ('kernel/time/timer.c', 'include/linux/jiffies.h', 'include/linux/ktime.h',
           'include/linux/pm_wakeup.h', 'drivers/base/power/wakeup.c', 'kernel/time/time.c')


def variants(work):
    data = json.loads((HERE/'pm.json').read_text())
    need(digest(SERIES) == '1a1a9c14d9657d9929e85776b2ec94e25b55028a54a0347839182d6f8f036f75',
         'series was not the tested #351 input')
    rows = json.loads(SERIES.read_bytes())
    original = work/'common'
    for f in (*EXTRACT, *TARGET.values()):
        need(digest(original/f) == data['sources_37_351'][f][1], f)
    results = []
    for mask in range(4):
        with tempfile.TemporaryDirectory() as d:
            tree = Path(d)
            for f in (*EXTRACT, *TARGET.values()):
                (tree/f).parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(original/f, tree/f)
            removed = []
            for bit, (patch, f) in enumerate(TARGET.items()):
                if mask & (1 << bit):
                    path = 'wildkernels_patches/common/'+patch
                    row, = [r for r in rows if r['path'] == path]
                    need(row['phase'] == 'opt' and digest(work/path) == row['source'] == row['applied'], path)
                    for args in (['-R', '--check'], ['-R'], ['--check']):
                        sp.run(['git', 'apply', '-p1', *args, str(work/path)], cwd=tree, check=True)
                    removed.append(path)
                need(digest(tree/f) == data['sources_37_351'][f][0 if mask & (1 << bit) else 1], f)
            outcome = run(tree)
            for hook, group in outcome.items():
                for key, value in group.items():
                    bit = 2 if key.endswith('/alarm') or key == 'late_alarm_at_bucket' else 1
                    need(value == data['stock' if mask & bit else 'trial'][hook][key], key)
            remain = [r for r in rows if r['path'] not in removed]
            results.append(dict(exclude=removed, count=len(remain),
                                opt=sum(r['phase'] == 'opt' for r in remain),
                                rows_checked=sum(map(len, outcome.values())),
                                files={p: digest(tree/p) for p in TARGET.values()}))
    return results


if __name__ == '__main__':
    print(json.dumps(variants(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
