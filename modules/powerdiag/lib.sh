#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Paths can be overridden only by the fixture harness, which sources this file.
# Every installed entry point sets the production paths explicitly.
PD_DATA=${PD_DATA:-/data/adb/powerdiag}
PD_RUN=${PD_RUN:-/dev/powerdiag}
PD_PROC=${PD_PROC:-/proc}
PD_SYS=${PD_SYS:-/sys}
PD_MAX_BOOTS=8
PD_PSTORE_MAX=6291456
PD_PSTORE_FILE_MAX=2097152
PD_STATUS_MAX=32768

pd_find_busybox() {
  for pd_candidate in /data/adb/ksu/bin/busybox /data/adb/magisk/busybox /data/adb/ap/bin/busybox /sbin/.magisk/busybox; do
    if [ -x "$pd_candidate" ]; then
      PD_BB=$pd_candidate
      export PD_BB
      return 0
    fi
  done
  return 1
}

bb() { "$PD_BB" "$@"; }

pd_valid_id() {
  [ "${#1}" -eq 36 ] || return 1
  case "$1" in ????????-????-????-????-????????????) ;; *) return 1 ;; esac
  case "$1" in *[!0-9a-f-]*) return 1 ;; esac
  pd_id_hex=$(printf '%s' "$1" | bb tr -d '-')
  [ "${#pd_id_hex}" -eq 32 ] || return 1
}

pd_private_dir() {
  # Never follow an unexpected directory symlink, including on an update.
  [ ! -L "$1" ] || return 1
  if [ -e "$1" ]; then
    [ -d "$1" ] || return 1
    [ "$(bb stat -c '%u:%a' "$1")" = "$(bb id -u):700" ] || return 1
    return 0
  fi
  bb mkdir -p "$1" || return 1
  [ -d "$1" ] && [ ! -L "$1" ] || return 1
  bb chmod 700 "$1" || return 1
}

pd_append() {
  [ ! -L "$1" ] || return 1
  (
    exec 8>> "$1" || exit 1
    bb flock -n 8 || exit 0
    pd_append_size=$(bb wc -c < "$1")
    [ "$pd_append_size" -lt "$PD_STATUS_MAX" ] || exit 0
    # Concurrent hooks cannot overshoot the bounded status-file budget.
    printf '%s\n' "$2" | bb head -c "$((PD_STATUS_MAX - pd_append_size))" >&8
  )
}

pd_status() {
  pd_append "$PD_BOOT/status.txt" "$1"
}

pd_init() {
  umask 077
  [ -n "$PD_BB" ] || pd_find_busybox || return 1
  PD_BOOT_ID=$(bb head -c 64 "$PD_PROC/sys/kernel/random/boot_id" 2>/dev/null)
  pd_valid_id "$PD_BOOT_ID" || return 1
  pd_private_dir "$PD_DATA" || return 1
  pd_private_dir "$PD_DATA/boots" || return 1
  pd_private_dir "$PD_RUN" || return 1
  PD_BOOT=$PD_DATA/boots/$PD_BOOT_ID
  if [ ! -d "$PD_BOOT" ]; then
    pd_count=0
    for pd_dir in "$PD_DATA"/boots/*; do
      [ -e "$pd_dir" ] || [ -L "$pd_dir" ] || continue
      # Unexpected names consume capacity too; never delete or repurpose them.
      pd_count=$((pd_count + 1))
    done
    if [ "$pd_count" -ge "$PD_MAX_BOOTS" ]; then
      if [ ! -e "$PD_DATA/CAPTURE_FULL" ] && [ ! -L "$PD_DATA/CAPTURE_FULL" ]; then
        printf 'Capture stopped at %s: limit=%s boots; previous evidence retained.\n' "$PD_BOOT_ID" "$PD_MAX_BOOTS" > "$PD_DATA/CAPTURE_FULL"
      fi
      return 2
    fi
    pd_private_dir "$PD_BOOT" || return 1
    printf 'powerdiag-v1\n' > "$PD_BOOT/.powerdiag-format"
  fi
  [ ! -L "$PD_BOOT" ] && [ -f "$PD_BOOT/.powerdiag-format" ] && [ ! -L "$PD_BOOT/.powerdiag-format" ] || return 1
  [ "$(bb cat "$PD_BOOT/.powerdiag-format")" = powerdiag-v1 ] || return 1
  pd_private_dir "$PD_BOOT" || return 1
  export PD_DATA PD_RUN PD_PROC PD_SYS PD_BB PD_BOOT PD_BOOT_ID
}

pd_stage_lock() {
  case "$1" in early|service|late|recorder) ;; *) return 1 ;; esac
  # Per-boot stage locks are intentionally not removed. A timed-out stage is
  # recorded as incomplete instead of repeatedly consuming storage or IPC logs.
  bb mkdir "$PD_RUN/$PD_BOOT_ID.$1" 2>/dev/null
}

pd_copy() {
  pd_source=$1 pd_dest=$2 pd_limit=$3
  [ ! -e "$pd_dest" ] && [ ! -L "$pd_dest" ] || return 0
  if [ ! -r "$pd_source" ]; then
    pd_status "unavailable source=$pd_source"
    return 0
  fi
  # Never mistake an interrupted write for a complete snapshot. Preserve an
  # old partial and allow one separate retry; pstore counts both toward quota.
  pd_partial=$pd_dest.partial
  if [ -e "$pd_partial" ] || [ -L "$pd_partial" ]; then pd_partial=$pd_dest.partial-2; fi
  if [ -e "$pd_partial" ] || [ -L "$pd_partial" ]; then
    pd_status "partial_retry_limit source=$pd_source"
    return 0
  fi
  bb head -c "$pd_limit" "$pd_source" > "$pd_partial" 2>/dev/null
  pd_rc=$?
  pd_size=$(bb wc -c < "$pd_partial")
  if [ "$pd_rc" -eq 0 ]; then
    # link() fails if the final name exists, even with concurrent hooks. Unlink
    # only the extra temporary name after successful commit of identical data.
    if bb ln "$pd_partial" "$pd_dest" 2>/dev/null; then
      bb rm "$pd_partial"
    else
      pd_status "copy_commit_collision source=$pd_source partial_retained=${pd_partial##*/}"
    fi
  else
    pd_status "copy_incomplete source=$pd_source partial_retained=${pd_partial##*/}"
  fi
  pd_status "copy source=$pd_source bytes=$pd_size limit=$pd_limit exit=$pd_rc (at-limit may be truncated)"
}

pd_command() {
  pd_dest=$1 pd_limit=$2 pd_seconds=$3
  shift 3
  [ ! -e "$pd_dest" ] && [ ! -L "$pd_dest" ] || return 0
  # Output is always bounded; timeout bounds ordinary userspace stalls. A
  # kernel task stuck in uninterruptible I/O cannot be forcibly timed out.
  (bb timeout -s TERM -k 1 "$pd_seconds" "$@" 2>&1
   printf '%s\n' "$?" > "$pd_dest.exit") | bb head -c "$pd_limit" > "$pd_dest"
  pd_size=$(bb wc -c < "$pd_dest")
  pd_rc=truncated_or_killed
  [ ! -f "$pd_dest.exit" ] || pd_rc=$(bb cat "$pd_dest.exit")
  pd_status "command output=${pd_dest##*/} bytes=$pd_size limit=$pd_limit exit=$pd_rc"
}

pd_identity() {
  [ ! -e "$PD_BOOT/identity.txt" ] && [ ! -L "$PD_BOOT/identity.txt" ] || return 0
  {
    printf 'format=powerdiag-v1\nboot_id=%s\ncapture_stage=%s\n' "$PD_BOOT_ID" "$1"
    printf 'capture_wall_utc='; bb date -u '+%Y-%m-%dT%H:%M:%SZ'
    printf 'capture_uptime='; bb head -c 128 "$PD_PROC/uptime"
    printf 'kernel='; bb head -c 4096 "$PD_PROC/version"
    printf '\nPON IPC timestamps are current-boot parse times, not reset-event times.\n'
    printf 'An absent file or an empty pstore does not prove a clean shutdown.\n'
  } > "$PD_BOOT/identity.txt" 2>/dev/null
}

pd_pstore_usage() {
  pd_remaining=$PD_PSTORE_MAX
  pd_files=0
  for pd_saved in "$PD_BOOT"/pstore/*; do
    [ -e "$pd_saved" ] || [ -L "$pd_saved" ] || continue
    [ -f "$pd_saved" ] && [ ! -L "$pd_saved" ] || {
      pd_status 'pstore_destination_unsafe; further capture skipped'; return 1;
    }
    pd_files=$((pd_files + 1))
    pd_size=$(bb wc -c < "$pd_saved")
    pd_remaining=$((pd_remaining - pd_size))
  done
}

pd_pstore_locked() {
  pd_private_dir "$PD_BOOT/pstore" || return 1
  pd_pstore_usage || return 1
  pd_sources=0
  for pd_file in "$PD_SYS"/fs/pstore/*; do
    [ -f "$pd_file" ] && [ ! -L "$pd_file" ] || continue
    pd_name=${pd_file##*/}
    case "$pd_name" in *[!a-zA-Z0-9._-]*|.*) continue ;; esac
    pd_sources=$((pd_sources + 1))
    [ ! -e "$PD_BOOT/pstore/$pd_name" ] && [ ! -L "$PD_BOOT/pstore/$pd_name" ] || continue
    if [ "$pd_files" -ge 16 ] || [ "$pd_remaining" -le 0 ]; then
      pd_status 'pstore_capture_cap_reached (sources were not erased)'
      break
    fi
    pd_limit=$PD_PSTORE_FILE_MAX
    [ "$pd_remaining" -ge "$pd_limit" ] || pd_limit=$pd_remaining
    pd_copy "$pd_file" "$PD_BOOT/pstore/$pd_name" "$pd_limit"
    pd_pstore_usage || return 1
  done
  [ "$pd_sources" -ne 0 ] || pd_status 'pstore_empty_or_unavailable at capture time'
}

pd_pstore() {
  # Inherit the same open-file description into head/ln, so even a timed-out
  # parent cannot leave an unaccounted writer racing another stage's quota.
  pd_lock_path=$PD_RUN/$PD_BOOT_ID.pstore.lock
  [ ! -L "$pd_lock_path" ] || return 1
  (
    exec 9>> "$pd_lock_path" || exit 1
    if ! bb flock -n 9; then
      pd_status 'pstore_capture_busy; later stage may fill missing files'
      exit 0
    fi
    pd_pstore_locked
  )
}

pd_properties() {
  for pd_prop in sys.boot.reason ro.boot.bootreason sys.boot.reason.last persist.sys.boot.reason persist.sys.boot.reason.history ro.build.version.release ro.build.version.sdk ro.product.device sys.boot_completed; do
    printf '%s=' "$pd_prop"
    /system/bin/getprop "$pd_prop" 2>/dev/null
  done
}

pd_state() {
  # Small explicit whitelist: no app logcat, accounts, identifiers or raw dumps.
  for pd_path in \
    "$PD_PROC/sys/kernel/panic" "$PD_PROC/sys/kernel/panic_on_oops" \
    "$PD_PROC/sys/kernel/panic_on_warn" "$PD_PROC/sys/kernel/panic_on_rcu_stall" \
    "$PD_SYS/kernel/reboot/mode" "$PD_SYS/power/state" "$PD_SYS/power/mem_sleep" \
    "$PD_SYS/kernel/dload/dload_mode" "$PD_SYS/kernel/dload/emmc_dload" \
    "$PD_SYS/module/qcom_dload_mode/parameters/download_mode" \
    "$PD_SYS/module/ramoops/parameters/console_size" "$PD_SYS/module/ramoops/parameters/ecc" \
    "$PD_SYS/module/ramoops/parameters/ftrace_size" "$PD_SYS/module/ramoops/parameters/max_reason" \
    "$PD_SYS/module/ramoops/parameters/mem_address" "$PD_SYS/module/ramoops/parameters/mem_size" \
    "$PD_SYS/module/ramoops/parameters/mem_type" "$PD_SYS/module/ramoops/parameters/pmsg_size" \
    "$PD_SYS/module/ramoops/parameters/record_size" "$PD_SYS/module/pstore/parameters/backend" \
    "$PD_SYS/power/suspend_stats"/* \
    "$PD_SYS/class/power_supply/battery/status" "$PD_SYS/class/power_supply/battery/health" \
    "$PD_SYS/class/power_supply/battery/capacity" "$PD_SYS/class/power_supply/battery/temp" \
    "$PD_SYS/class/power_supply/battery/voltage_now" "$PD_SYS/class/power_supply/battery/current_now" \
    "$PD_SYS/class/power_supply/battery/charge_counter"; do
    [ -f "$pd_path" ] && [ -r "$pd_path" ] || continue
    printf '\n[%s]\n' "$pd_path"
    bb head -c 4096 "$pd_path" 2>/dev/null
    printf '\n'
  done
}

pd_device_tree() {
  printf 'DT properties below are big-endian bytes, not host-endian decimal.\n'
  printf 'Module parameters can retain stale defaults (notably mem_type/ecc).\n'
  printf 'Use DT plus the kernel powerdiag-v1: probe message for effective platform data.\n'
  for pd_node in "$PD_SYS/firmware/devicetree/base/soc/qcom_ramoops"; do
    for pd_property in compatible status mem-type record-size console-size pmsg-size ftrace-size ecc-size memory-region; do
      pd_path=$pd_node/$pd_property
      [ -f "$pd_path" ] && [ -r "$pd_path" ] || continue
      printf '\n[%s]\n' "$pd_path"
      bb head -c 256 "$pd_path" | bb od -An -tx1 -v
    done
  done
  for pd_node in "$PD_SYS"/firmware/devicetree/base/reserved-memory/*ramoops*; do
    [ -d "$pd_node" ] || continue
    for pd_property in compatible size reg alignment no-map reusable phandle linux,phandle; do
      pd_path=$pd_node/$pd_property
      [ -f "$pd_path" ] && [ -r "$pd_path" ] || continue
      printf '\n[%s]\n' "$pd_path"
      if [ -s "$pd_path" ]; then bb head -c 256 "$pd_path" | bb od -An -tx1 -v
      else printf '(present, zero-length boolean property)\n'; fi
    done
  done
}
