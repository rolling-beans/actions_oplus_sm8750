#!/usr/bin/env python3
"""Read stock #37 raw images with dump.erofs. Compare BTF without loading code."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys

IMAGES = {
    "boot": "d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e",
    "system_dlkm": "1d1fa2ce7ac75d62534160802c0e17f21fd62149aaea0b823c0e3b00a1d0c7ba",
    "vendor_dlkm": "99c88841c170e1dc7fdf6eec589efee493a7cbaad74199e2a6200c212587da04",
}
MODULES = "58d58e6715a18270097b3556be31e0c28c4429897fa08efbf757d15b96db0d2f"
VALID = re.compile(rb"[A-Za-z_.][A-Za-z0-9_.]{0,511}")


def need(test, why):
    if not test:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def btf_section(data):
    h = unpack_from("<16sHHIQQQIHHHHHH", data)
    need(h[0][:6] == b"\x7fELF\x02\x01" and h[2] == 183 and h[11] == 64, "ELF")
    sections = [unpack_from("<IIQQQQIIQQ", data, h[6] + 64 * i) for i in range(h[12])]
    names = sections[h[13]][4]
    results = [data[s[4]:s[4] + s[5]] for s in sections
               if data.startswith(b".BTF\0", names + s[0])]
    need(len(results) == 1, "BTF section")
    return results[0]


def cstring(strings, offset):
    if offset >= len(strings):
        return b""
    return strings[offset:strings.index(0, offset)]


def read_btf(data, split=False, collect=None):
    magic, ver, flags, h, start, size, pos, n = unpack_from("<HBBIIIII", data)
    need((magic, ver, flags) == (0xeb9f, 1, 0) and h + pos + n == len(data), "BTF header")
    strings = data[h + pos:]
    layouts = defaultdict(list)
    refs = set()
    off = h + start
    end = off + size
    count = 0
    while off < end:
        name, info, val = unpack_from("<III", data, off)
        off += 12
        count += 1
        k, length, flag = info >> 24 & 31, info & 65535, info >> 31
        need(1 <= k <= 19, "BTF kind")
        if collect is not None:
            # Base IDs start at 1. Capture declared type edges before relocation.
            edges = []
            if k in (2, 8, 9, 10, 11, 12, 13, 14, 17, 18):
                edges.append(val)
            if k == 3:
                edges.extend(unpack_from("<II", data, off))
            if k in (4, 5, 13, 15):
                stride = 8 if k == 13 else 12
                for j in range(length):
                    edges.append(unpack_from("<I", data, off + (0 if k == 15 else 4) + stride * j)[0])
            desc = ""
            if not split and k in (4, 5) and name:
                desc = ("struct " if k == 4 else "union ") + cstring(strings, name).decode()
            collect.append((k, desc, tuple(edges)))
        if split and name and k in (4, 5, 6, 7, 8, 12, 14, 15, 19):
            refs.add(name)
        if k in (4, 5):
            members = []
            for j in range(length):
                field, _, bits = unpack_from("<III", data, off + 12 * j)
                if split:
                    if field:
                        refs.add(field)
                elif name:
                    members.append((cstring(strings, field).decode(), bits & 0xffffff if flag else bits,
                                    bits >> 24 if flag else 0))
            if not split and name:
                key = ("struct " if k == 4 else "union ") + cstring(strings, name).decode()
                layouts[key].append((val, tuple(members)))
        if split and k in (6, 19):
            for j in range(length):
                refs.add(unpack_from("<I", data, off + (8 if k == 6 else 12) * j)[0])
        off += {1: 4, 3: 12, 4: 12 * length, 5: 12 * length, 6: 8 * length,
                13: 8 * length, 14: 4, 15: 12 * length, 17: 4, 19: 12 * length}.get(k, 0)
    need(off == end, "BTF end")
    return dict(sha256=digest(data), types=count, str_len=n), strings, layouts, refs


def compare_layouts(a, b):
    # Top level offsets and bitfield widths only. No recursive type inference.
    pairs = [k for k in sorted(a.keys() & b.keys()) if len(a[k]) == len(b[k]) == 1]
    diff = {}
    for key in pairs:
        (old, om), (new, nm) = a[key][0], b[key][0]
        if (old, om) == (new, nm):
            continue
        def fields(m):
            return {f: (pos, bits) for f, pos, bits in m if f}
        x, y = fields(om), fields(nm)
        changes = sorted(k for k in x.keys() | y.keys() if x.get(k) != y.get(k))
        diff[key] = [old, new, len(changes), changes[:8]]
    return dict(unique_both=len(pairs), different=diff,
                common_ambiguous=len(a.keys() & b.keys()) - len(pairs),
                stock_only=len(a.keys() - b.keys()), candidate_only=len(b.keys() - a.keys()))


def check_module(data, old, new, base, targets):
    linked = []
    _, local, _, refs = read_btf(btf_section(data), split=True, collect=linked)
    # From all local types follow base wrappers and prototypes. Stop at base
    # structures, unions and enums. A declaration does not prove a field load.
    todo = {x for _, _, edges in linked for x in edges if 0 < x < len(base)}
    reach, seen = set(), set()
    while todo:
        ix = todo.pop()
        seen.add(ix)
        kind, tag, edges = base[ix]
        if tag in targets:
            reach.add(tag)
        if kind not in (4, 5, 6, 19):
            todo.update(x for x in edges if x and x not in seen)
    def name(base, offset):
        return cstring(base, offset) if offset < len(base) else cstring(local, offset - len(base))
    mismatch = 0
    bad = []
    for offset in sorted(refs):
        x, y = name(old, offset), name(new, offset)
        need(VALID.fullmatch(x), ("stock identifier", offset, x))
        mismatch += x != y
        if not VALID.fullmatch(y):
            bad.append([offset, x.decode(), y[:60].decode("ascii", "replace")])
    return [len(refs), mismatch, len(bad), bad[:1], sorted(reach)]


# Correlate selected options with real definitions. An ELF match alone does
# not prove a specific preprocessor branch or an active device.
MARKERS = """
ARM_SMMU_QCOM composite arm_smmu arm_smmu_qcom_tlb_sync
DRM_MSM_HELPER selects drm_display_helper drm_dp_128b132b_link_training_failed
DRM_MSM_HELPER selects drm_dp_aux_bus devm_of_dp_aux_populate_bus
GH_PROXY_SCHED composite gunyah_loader gh_proxy_sched_init
HAPTIC_FEEDBACK directory haptic_feedback oplus_haptic_track_dev_err
INTERCONNECT_QCOM_RPMH_POSSIBLE dependency icc-rpmh qcom_icc_rpmh_probe
MMC_CRYPTO_QTI composite cqhci cqhci_qti_crypto_init
OPLUS_CHG_TEST_KIT related test-kit test_feature_register
OPLUS_CHG_V2 related oplus_chg_v2 oplus_adsp_voocphy_enable bq27z561_check_iic_recover oplus_sn28z729_get_batt_auth sc8547a_cp_adc_enable sc96257_check_fw nfg8011b_deep_deinit mpc7022_check_iic_recover chip_sc7637_probe oplus_tps6128xd_retry_init_work chip_sy6603_probe nu1669_check_ldo_on_work sc8547d_cp_adc_enable sc8517_charger_driver oplus_ufcs_adapter_id_to_protocol_type
OPLUS_DEVICE_IFNO directory device_info check_id_match
OPLUS_FEATURE_BOOTLOADER_LOG related bootloader_log bootloader_log_probe
OPLUS_FEATURE_BOOTMODE related boot_mode board_boot_mode_init
OPLUS_FEATURE_BUILDVARIANT related buildvariant build_variant
OPLUS_FEATURE_CDT related cdt_integrity cdt
OPLUS_FEATURE_CHARGERPRESENT related oplus_charger_present charger_present
OPLUS_FEATURE_FEEDBACK related kernel_fb oplus_kevent_fb
OPLUS_FEATURE_FTMMODE related oplus_ftm_mode oplus_ftm_mode
OPLUS_FEATURE_MM_FEEDBACK directory oplus_mm_kevent mm_fb_genl_family
OPLUS_FEATURE_MM_FEEDBACK directory oplus_mm_kevent_fb upload_mm_fb_kevent_to_atlas_limit
OPLUS_FEATURE_OLC related olc olc_raise_exception
OPLUS_FEATURE_OPLUSBOOT related oplusboot bootmode
OPLUS_FEATURE_OPROJECT related oplus_bsp_boot_projectinfo get_project
OPLUS_FEATURE_RECORD_MDMRST directory oplus_mdmrst mdmrst_read
OPLUS_FPGA_NOTIFY directory oplus_bsp_fpga_notify fpga_call_notifier
OPLUS_FW_UPDATE directory oplus_bsp_fw_update request_firmware_select
OPLUS_HAPTIC_COMMON directory oplus_haptic aw8692x_auto_bst_enable sih_waveform_index_show
OPLUS_I2C_RST_NOTIFY related oplus_gauge_i2c_rst i2c_rst_call_notifier
OPLUS_MAGCVR_NOTIFY directory oplus_magcvr_notify magcvr_event_call_notifier
OPLUS_TRACKPOINT_REPORT directory oplus_trackpoint_report trackpoint_report
OPLUS_UFCS_CLASS related ufcs_class ufcs_verify_adapter
OPLUS_UFS_DRIVER directory ufs-oplus-dbg create_devinfo_ufs
OPLUS_WIRELESS_PEN related oplus_wireless_pen cps8601_bl
QTI_BATTERY_CHARGER api oplus_chg_v2 qti_battery_charger_get_prop register_hboost_event_notifier unregister_hboost_event_notifier
TOUCHPANEL_NOTIFY directory oplus_bsp_tp_notify touchpanel_event_call_notifier
USB_CONFIGFS_F_CCID selects usb_f_ccid ccid_alloc
USB_CONFIGFS_F_CDEV selects usb_f_cdev f_cdev_ioctl
USB_CONFIGFS_F_GSI selects usb_f_gsi ipa_ready_callback
USB_CONFIGFS_F_QDSS selects usb_f_qdss usb_qdss_write
USB_CONFIGFS_RNDIS selects usb_f_rndis rndis_msg_parser
CFG80211 feature cfg80211 builtin_regdb_keys load_builtin_regdb_keys shipped_regdb_certs valid_regdb nl80211_testmode_do
SCSI_UFS_QCOM feature ufs_qcom ufsf_init ufshid_trigger_work_fn
QCOM_DMABUF_HEAPS feature qcom_dma_heaps carveout_heap_allocate cma_heap_allocate qcom_system_heap_create secure_system_heap_prefetch_work
QCOM_MINIDUMP feature minidump md_ktask_stack_buf minidump_ftrace_dump
QCOM_WDT_CORE feature qcom_wdt_core dev_attr_wakeup_enable
MSM_SYSSTATS feature msm_sysstats sysstats_meminfo_user_cmd
USB_XHCI_SIDEBAND feature xhci-sideband xhci_ring_to_sgtable
SND_USB_AUDIO_QMI feature snd-usb-audio-qmi qmi_uaudio_stream_req_msg_v01_ei
IPC_LOGGING feature qcom_ipc_logging add_deserialization_func
QRTR feature qrtr qrtr_ns_init
""".strip().splitlines()


def defined(data):
    h = unpack_from("<16sHHIQQQIHHHHHH", data)
    sections = [unpack_from("<IIQQQQIIQQ", data, h[6] + 64 * i) for i in range(h[12])]
    for sec in sections:
        if sec[1] != 2:
            continue
        strings = sections[sec[6]][4]
        for j in range(sec[4], sec[4] + sec[5], sec[9]):
            name, info, _, ix, _, size = unpack_from("<IBBHQQ", data, j)
            if info & 15 in (1, 2) and 0 < ix < len(sections) and size and sections[ix][2] & 2:
                yield cstring(data, strings + name).decode()


def main(root, candidate):
    images = {key: root / (key + ".img") for key in IMAGES}
    for key, path in images.items():
        with path.open("rb") as f:
            h = sha256()
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
            need(h.hexdigest() == IMAGES[key], key)
    with images["boot"].open("rb") as f:
        f.seek(24015024)
        stock = f.read(6174289)
    base = [None]
    old, a, ax, _ = read_btf(stock, collect=base)
    new, b, bx, _ = read_btf(candidate.read_bytes())
    layouts = compare_layouts(ax, bx)
    rows, hashes, verified = {}, {}, []
    wanted = defaultdict(list)
    for line in MARKERS:
        option, evidence, module, *names = line.split()
        wanted[module + ".ko"].append(("CONFIG_" + option, evidence, names))
    for part, count in (("system_dlkm", 95), ("vendor_dlkm", 498)):
        def dump(*args):
            return subprocess.check_output(["dump.erofs", *args, images[part]])
        listing = dump("--ls", "--path=/lib/modules").decode()
        names = [s.split()[-1] for s in listing.splitlines() if s.endswith(".ko")]
        need(len(names) == count, "module count")
        for file in sorted(names):
            need("/" not in file and file not in rows, file)
            data = dump("--cat", "--path=/lib/modules/" + file)
            hashes[file] = digest(data)
            rows[file] = check_module(data, a, b, base, layouts["different"])
            if file in wanted:
                symbols = set(defined(data))
                for key, evidence, required in wanted.pop(file):
                    need(symbols.issuperset(required), (file, set(required) - symbols))
                    verified.append([key, evidence, file, required])
    need(not wanted, "missing modules")
    need(digest("".join(f"{k} {v}\n" for k, v in sorted(hashes.items())).encode()) == MODULES, "modules")
    return dict(stock=old, candidate=new, layouts=layouts, modules=rows, markers=sorted(verified),
                fields=["distinct_offsets", "changed_strings", "invalid_names", "first_invalid", "stock_type_references"])


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
