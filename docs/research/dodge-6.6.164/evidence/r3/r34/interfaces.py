#!/usr/bin/env python3
"""Compare selected vmlinux struct layouts, including duplicate names. No module relocation."""
import json
from pathlib import Path
import sys
from bpf37 import BASE, BTF, require, sha

GROUPS = {
    'startup': 'module module_layout module_kobject device device_driver dev_pm_ops iommu_domain arm_smmu_device',
    'power': 'dev_pm_info wakeup_source wakelock timer_list alarm hrtimer cpuidle_device cpufreq_policy regulator_dev power_supply power_supply_desc',
    'thermal_cpu': 'thermal_zone_device thermal_governor thermal_cooling_device thermal_trip sched_entity task_struct rq cpufreq_driver',
    'storage': 'ufs_hba ufs_hba_variant_ops scsi_host_template scsi_device request_queue gendisk block_device bio file inode',
    'peripherals': 'usb_device usb_driver usb_interface usb_ep usb_gadget usb_hcd tty_port tty_driver input_dev',
    'display_audio': 'dma_buf dma_fence drm_device drm_panel drm_connector drm_crtc snd_card snd_pcm snd_pcm_substream',
    'network': 'net_device sk_buff sock wiphy ieee80211_hw hci_dev rfcomm_dev',
}


def shape(b, tid):
    k, name, size, members = b.types[tid]
    require(k == 4, name)
    # Offset, width and the immediate kind, name and storage of each member.
    # Do not recurse via pointers or include numeric BTF IDs in a signature.
    def member(t, depth=0):
        require(depth < 16, 'array nesting')
        kind, title, size, args = b.types[b.unqual(t)]
        if kind == 2:
            return (kind, 8)
        if kind == 3:
            return (kind, args[0][2], member(args[0][0], depth+1))
        require(kind in (1, 4, 5, 6, 16, 19), (kind, title))
        return kind, title, size
    return (size, tuple((field, bit, width, member(t)) for field, t, bit, width in members))


def compare(bases):
    out = {}
    for group, names in GROUPS.items():
        for name in names.split():
            keys = [b.ids[4, name] for b in bases]
            sig = [{shape(b, i) for i in ids} for b, ids in zip(bases, keys)]
            if not all(keys):
                state = 'missing_definition'
            elif any(len(x) > 1 for x in sig):
                state = 'ambiguous'
            else:
                state = 'same' if sig[0] == sig[1] else 'different'
            row = dict(group=group, state=state, copies=list(map(len, keys)),
                       sizes=[sorted({s for s, m in v}) for v in sig],
                       distinct=list(map(len, sig)))
            if state == 'different':
                old, new = (next(iter(x))[1] for x in sig)
                row['old_only'] = [f[0] or '@bit'+str(f[1]) for f in old if f not in new][:12]
                row['new_only'] = [f[0] or '@bit'+str(f[1]) for f in new if f not in old][:12]
                details = []
                for b, ids in zip(bases, keys):
                    versions = []
                    for tid in ids:
                        detail = {}
                        for label, t, bit, width in b.types[tid][3]:
                            inner = b.types[b.unqual(t)]
                            if not label and inner[0] == 5:
                                detail[str(bit//8)] = [m[0] for m in inner[3] if m[0]]
                        versions.append(detail)
                    require(all(v == versions[0] for v in versions), 'union variants')
                    details.append(versions[0])
                old_union, new_union = details
                row['changed_union_members'] = {
                    off: [old_union.get(off), new_union.get(off)]
                    for off in old_union.keys() | new_union.keys()
                    if old_union.get(off) != new_union.get(off)}
            out[name] = row
    return out


if __name__ == '__main__':
    data = [Path(p).read_bytes() for p in sys.argv[1:]]
    require(list(map(sha, data)) == BASE, 'expected #37 followed by #351')
    print(json.dumps(compare(list(map(BTF, data))), indent=2, sort_keys=True))
