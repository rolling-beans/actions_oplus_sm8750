#!/system/bin/sh
MODDIR=${0%/*}
PD_DATA=/data/adb/powerdiag PD_RUN=/dev/powerdiag PD_PROC=/proc PD_SYS=/sys PD_BB=
. "$MODDIR/lib.sh"
set -C
pd_init || exit 0
pd_stage=$1
pd_stage_lock "$pd_stage" || exit 0
pd_status "stage_start=$pd_stage origin=${2:-$pd_stage} uptime=$(bb head -c 128 /proc/uptime)"
case "$pd_stage" in
  early)
    pd_identity "${2:-post-fs-data}"
    pd_pstore
    if [ -x "$MODDIR/bin/powerdiag-recorder" ]; then
      "$MODDIR/bin/powerdiag-recorder" --seal "$PD_BOOT" >/dev/null 2>&1
      pd_status "early_snapshot_fdatasync_exit=$?"
    fi
    ;;
  service)
    pd_identity service-fallback
    # Start listening before any potentially slow kernel/sysfs/debugfs reads.
    if [ -e "$PD_DATA/NO_RECORDER" ]; then
      pd_status 'recorder_disabled_by_NO_RECORDER'
    elif [ -x "$MODDIR/bin/powerdiag-recorder" ] && pd_stage_lock recorder; then
      "$MODDIR/bin/powerdiag-recorder" "$PD_BOOT" >/dev/null 2>&1 &
      pd_status "recorder_started pid=$! (see events/recorder-status.txt for admission/errors)"
    else
      pd_status 'recorder_unavailable_or_already_started'
    fi
    # The service fallback only fills missing pstore files; no source is erased.
    pd_pstore
    if [ ! -d "$PD_RUN/$PD_BOOT_ID.early" ]; then
      pd_status 'early_hook_not_observed; service fallback may be too late'
    fi
    pd_command "$PD_BOOT/dmesg-service.txt" 1048576 5 /system/bin/dmesg -r
    pd_copy /proc/bootloader_log "$PD_BOOT/bootloader-log.txt" 1048576
    pd_copy /proc/config.gz "$PD_BOOT/kernel-config.gz" 262144
    pd_properties | bb head -c 65536 > "$PD_BOOT/boot-properties.txt"
    pd_state | bb head -c 262144 > "$PD_BOOT/state-service.txt"
    pd_device_tree | bb head -c 32768 > "$PD_BOOT/ramoops-device-tree.txt"
    pd_parent_ns=$(bb readlink /proc/self/ns/mnt)
    pd_command "$PD_BOOT/debugfs.txt" 262144 6 /system/bin/unshare -m /system/bin/sh "$MODDIR/private-debugfs.sh" "$pd_parent_ns"
    if [ -x "$MODDIR/bin/powerdiag-recorder" ]; then
      "$MODDIR/bin/powerdiag-recorder" --seal "$PD_BOOT" >/dev/null 2>&1
      pd_status "service_snapshot_fdatasync_exit=$?"
    fi
    ;;
  late)
    pd_identity "${2:-late}"
    pd_pstore
    {
      printf 'capture_origin=%s\n' "${2:-late}"
      printf 'capture_uptime='; bb head -c 128 /proc/uptime
      pd_properties
      pd_state
    } | bb head -c 262144 > "$PD_BOOT/state-late.txt"
    pd_command "$PD_BOOT/dmesg-late.txt" 1048576 5 /system/bin/dmesg -r
    if [ -x "$MODDIR/bin/powerdiag-recorder" ]; then
      "$MODDIR/bin/powerdiag-recorder" --seal "$PD_BOOT" >/dev/null 2>&1
      pd_status "late_snapshot_fdatasync_exit=$?"
    fi
    ;;
  *) exit 0 ;;
esac
pd_status "stage_done=$pd_stage uptime=$(bb head -c 128 /proc/uptime)"
