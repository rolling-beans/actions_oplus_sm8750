#!/usr/bin/env python3
"""Compile selected functions from two trusted source trees with host PM stubs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PATHS = """drivers/base/power/main.c drivers/base/power/wakeup.c
include/linux/jiffies.h include/linux/ktime.h include/linux/pm_wakeup.h
include/trace/hooks/timer.h include/uapi/linux/bpf.h kernel/bpf/btf.c
kernel/bpf/dmabuf_iter.c kernel/bpf/syscall.c kernel/bpf/verifier.c
kernel/module/main.c kernel/module/signing.c kernel/power/autosleep.c
kernel/power/main.c kernel/power/process.c kernel/power/suspend.c
kernel/power/wakelock.c kernel/sched/idle.c kernel/time/alarmtimer.c
kernel/time/tick-sched.c kernel/time/time.c kernel/time/timer.c""".split()


def need(x, why):
    if not x:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def extract(tree, temp):
    def read(name):
        return (tree/name).read_text()

    def function(text, sig):
        i = text.index('\n'+sig)
        # Discard forward declarations and select the first definition.
        while ';' in text[i:text.index('\n{', i)]:
            i = text.index('\n'+sig, i+1)
        return text[i:text.index('\n}', i)+2]+'\n'

    timer = read('kernel/time/timer.c')
    msec = read('include/linux/jiffies.h')
    clock = read('include/linux/ktime.h')
    wh = read('include/linux/pm_wakeup.h')
    wake = read('drivers/base/power/wakeup.c')
    lock = read('kernel/power/wakelock.c')
    alarm = read('kernel/time/alarmtimer.c')
    part = timer[timer.index('#define LVL_CLK_SHIFT'):timer.index('/*\n * The resulting wheel size')]
    part += function(timer, 'static inline unsigned calc_index(')
    part += function(timer, 'static int calc_wheel_index(')
    part += next(x for x in msec.splitlines() if x.startswith('#define MAX_JIFFY_OFFSET'))+'\n'
    part += function(msec, 'static inline unsigned long _msecs_to_jiffies(')
    part += function(read('kernel/time/time.c'), 'unsigned long __msecs_to_jiffies(')
    part += function(clock.split('#else /* BITS_PER_LONG < 64 */')[1], 'static inline s64 ktime_divns(')
    part += function(clock, 'static inline s64 ktime_to_ms(')
    (temp/'extract.h').write_text(part)
    part = ''.join(function(wake, sig) for sig in (
        'void __pm_stay_awake(', 'void __pm_relax(', 'static void pm_wakeup_timer_fn(',
        'void pm_wakeup_ws_event(', 'void pm_wakeup_dev_event('))
    part += function(wh, 'static inline void __pm_wakeup_event(')
    part += function(wh, 'static inline void pm_wakeup_event(')
    part += function(lock, 'int pm_wake_lock(')+function(lock, 'int pm_wake_unlock(')
    body = function(alarm, 'static int alarmtimer_suspend(')
    part += '\nstatic int alarm_window(struct device *dev, ktime_t min) {\n'
    part += body[body.index('\tif (min == 0)'):body.index('\ttrace_alarmtimer_suspend(')]
    part += '\treturn 1; /* sentinel: continue into RTC branch outside test */\n}\n'
    (temp/'events.h').write_text(part)


def run(tree):
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        extract(tree, temp)
        exe = temp/'pm_cases'
        sp.run(['cc', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', d,
                str(HERE/'pm_cases.c'), '-o', str(exe)], check=True)
        lines = sp.check_output([exe], text=True).splitlines()
    out = {'plain': {}, 'qcom': {}}
    for line in lines:
        *names, hook, ms, expiry, bucket, active, fires = line.split()
        group = out['qcom' if int(hook) else 'plain']
        key = '/'.join(names)
        if key == 'after134':
            key = prev.split('/')[0]+'/after134'
        need(key not in group, key)
        group[key] = list(map(int, [ms, expiry, bucket, active, fires]))
        prev = key
    for group in out.values():
        for label in ('start', 'after134'):
            rows = [group.pop('phase%d/%s' % (i, label)) for i in range(8)]
            if label == 'start':
                group['requested_ticks_by_phase'] = [r[1]-i if r[1] else None for i, r in enumerate(rows)]
                group['bucket_ticks_by_phase'] = [r[2]-i if r[2] else None for i, r in enumerate(rows)]
            else:
                group['active_after_134_ticks'] = [r[3] for r in rows]
    return out


def main(stock, prepared, artifact):
    path = artifact/'production-evidence/prepared-files.jsonl.gz'
    config = artifact/'kout/.config'
    need(digest(path) == '8c604dc0759d44ee0a5248eeed543f89676c554d713a345a43f8c5746eb65b6d', 'manifest')
    need(digest(config) == 'db41b2f3e4abf2fd8c34d3d49cbf80e128921004f84614370db8f46f3f301d02', 'config')
    with gzip.open(path) as f:
        manifest = {s: h for mode, h, s in map(json.loads, f)}
    table = {p: [digest(stock/p), manifest[p]] for p in PATHS}
    # This file was additionally modified during setup. It is not input to the PM harness.
    for p in PATHS:
        if p != 'kernel/bpf/syscall.c':
            need(digest(prepared/p) == manifest[p], p)
    return dict(sources_37_351=table, config=digest(config), manifest=digest(path),
                columns=['last_timed_ms', 'timer_expires', 'bucket', 'active', 'expire_count'],
                stock=run(stock), trial=run(prepared))


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
