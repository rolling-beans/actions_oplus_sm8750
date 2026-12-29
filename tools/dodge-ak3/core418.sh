# Dodge-specific replacements for AK3 device setup and full-image I/O.
# No automatic slot selection, mounting or post-install modules.
say48() { printf 'ui_print %s\n' "$*"; }
halt48() { say48 "STOP $*"; exit 1; }
same48() { [ "$(digest48 "$1")" = "$2" ] || halt48 "HASH $1"; }
regular48() {
  [ -f "$1" ] && [ ! -L "$1" ] && [ "$(stat -Lc %s "$1")" = "$2" ] || halt48 "FILE $1"
  same48 "$1" "$3"
}

# Query the boot HAL directly. Never infer the real slot from a property
# temporarily set by the manager. Only the six getter transaction IDs below.
query48() {
  ref48=$1
  shift
  case "$*" in
    1|2|3|4|"6 i32 1"|"7 i32 1") ;;
    *) halt48 GETTER ;;
  esac
  answer48=$(timeout 8 service call android.hardware.boot.IBootControl/default "$@") ||
    halt48 "HAL_TIMEOUT $1"
  expected48="0000000$ref48"
  # Fail on service errors, unexpected parcel shape or extra status lines.
  printf '%s\n' "$answer48" | awk -v ref="$expected48" '
    NR==1 && NF==5 && $1=="Result:" && $2=="Parcel(" &&
    $3=="00000000" && length($3)==8 && ("v" $4)==("v" ref) && $5 ~ /[)]$/ {ok=1}
    END {exit !(NR==1 && ok==1)}' || halt48 "HAL $1"
}

ota48() {
  [ "$(getprop ro.boot.slot_suffix)" = _b ] &&
    [ "$(grep '^androidboot[.]slot_suffix' /proc/bootconfig)" = 'androidboot.slot_suffix = "_b"' ] ||
    halt48 BOOTCONFIG
  query48 1 1
  query48 1 2
  query48 2 3
  query48 0 4
  query48 1 6 i32 1
  query48 1 7 i32 1
  [ -f /metadata/ota/state ] && [ ! -s /metadata/ota/state ] || halt48 OTA_STATE
  listing48=$(ls -A /metadata/ota) || halt48 OTA_DIRECTORY
  case "$listing48" in *snapshot-boot*) halt48 SNAPSHOT_BOOT ;; esac
  snaps48=$(ls -A /metadata/ota/snapshots) || halt48 SNAPSHOT_DIRECTORY
  [ -z "$snaps48" ] && [ ! -e /postinstall/tmp ] || halt48 SNAPSHOTS
  misc48=$(od -An -tx1 -j32768 -N7 /dev/block/by-name/misc) || halt48 MISC_READ
  [ "$(printf '%s' "$misc48" | tr -d '[:space:]')" = 02b00a74560001 ] || halt48 MISC
}

# Resolve both the partition name and the backing block device identity.
# Use the canonical nodes for subsequent I/O and check the aliases again.
node48() {
  [ "$(readlink -f "$1")" = "$2" ] || halt48 ALIAS_CHANGED
  case "$2" in /dev/block/*) ;; *) halt48 NOT_BLOCK_PATH ;; esac
  [ "$(stat -Lc %F "$2")" = "block device" ] || halt48 TYPE
  [ "$(blockdev --getsize64 "$2")" = "$3" ] || halt48 SIZE
  if [ "$1" = "$BLOCK" ]; then
    [ "$(blockdev --getro "$2")" = 0 ] || halt48 READ_ONLY
  fi
  entry48=/sys/class/block/${2##*/}/uevent
  [ "$(grep '^PARTNAME=' "$entry48")" = "PARTNAME=${1##*/}" ] || halt48 PARTNAME
  maj48=$(stat -Lc %t "$2") && min48=$(stat -Lc %T "$2") || halt48 MAJOR_MINOR
  [ "$(grep '^MAJOR=' "$entry48")" = "MAJOR=$((0x$maj48))" ] &&
    [ "$(grep '^MINOR=' "$entry48")" = "MINOR=$((0x$min48))" ] || halt48 DEVICE_ID
}
nodes48() {
  node48 "$BLOCK" "$devboot48" 100663296
  node48 "$INITBLOCK" "$devinit48" 8388608
  [ "$devboot48" != "$devinit48" ] || halt48 ALIAS_COLLISION
}

# Fixed ARM64 BakaSU release. Query package metadata only, never invoke ksud.
manager412a() {
  pkg412=com.resukisu.resukisu
  daemon412=7535cd850f46aac2be6fa42323019077c463261244520488a19cdb4636d067b8
  same48 /data/adb/ksud "$daemon412"
  versions412=$(pm list packages --show-versioncode "$pkg412") || halt48 APP_QUERY
  printf '%s\n' "$versions412" | grep -Fxq "package:$pkg412 versionCode:35354" || halt48 APP_VERSION
  base412=$(pm path "$pkg412") || halt48 APP_QUERY
  printf '%s\n' "$base412" | awk '
    NR==1 && /^package:\/data\/app\/[^[:space:]]+\/base[.]apk$/ {ok=1}
    END {exit !(NR==1 && ok==1)}' || halt48 APP_LAYOUT
  apk412=${base412#package:}
  regular48 "$apk412" 11227592 738d8625a65ae5a907423805382615082015b0f361b368804944da1fdb2d0fe0
  regular48 "${apk412%/*}/lib/arm64/libksud.so" 6085435 "$daemon412"
}

# Prior approvals can never authorize this archive, including dangling links.
no_legacy418() {
  for old418 in /data/adb/ksu/dodge-354.allow /data/adb/ksu/dodge-354-r410.allow /data/adb/ksu/dodge-354-r412a.allow; do
    [ ! -e "$old418" ] && [ ! -L "$old418" ] || halt48 LEGACY_AUTH
  done
}

live418() {
  [ "$(id -u)" = 0 ] && [ "$(getenforce)" = Enforcing ] || halt48 CONTEXT
  [ "$(file_getprop anykernel.sh do.devicecheck)" = 1 ] || halt48 DEVICE_POLICY
  [ "$(getprop ro.crdroid.device)" = dodge ] && [ "$(getprop ro.product.device)" = OP5D0DL1 ] &&
    [ "$(getprop ro.crdroid.display.version)" = v13.2-20261222 ] &&
    [ "$(getprop ro.crdroid.build.version)" = 13.2 ] &&
    [ "$(getprop ro.build.version.sdk)" = 37 ] &&
    [ "$(getprop ro.build.version.incremental)" = 37 ] || halt48 ROM
  [ "$(uname -r)" = 6.6.164-palaziks-ShiftPorts ] &&
    [ "$(getprop sys.boot_completed)" = 1 ] && [ "$(getprop vendor.all.modules.ready)" = 1 ] ||
    halt48 RUNNING_KERNEL
  same48 /sys/kernel/notes 5270a36ed3090572bc1b6eaf439eb35a521b8f22e777c0acdb97857a50358cde
  same48 /sys/kernel/btf/vmlinux f1806356aae5fb78a37e29ff4d3d24f128e28bd45ac56a9ebd8e9a0398380a98
  awk '$1 == "kernelsu" {bad=1} NF>0 {seen=1} END {exit (bad || !seen)}' /proc/modules ||
    halt48 UNEXPECTED_LKM_OR_UNREADABLE
  manager412a
}

controls418() {
  same48 /dev/block/by-name/vbmeta_b 8541a84de20e6e8834e92730fd7c7edd82e9ffb24fbeb2fe1cadfaf7324a74f7
  same48 /dev/block/by-name/recovery_b 1e9d0550213855de37a52aa1be099526b2143bd92cc6a1140392c866cd619d5a
  same48 /dev/block/by-name/vendor_boot_b 2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed
  same48 /dev/block/by-name/dtbo_b 6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d
}

baseline418() {
  no_legacy418
  live418
  controls418
  same48 "$ZIPFILE" "$zip48"
  regular48 "$BOOTIMG" 100663296 "$BOOT_NEW"
  ota48
  nodes48
  same48 "$devboot48" "$BOOT_OLD"
  same48 "$devinit48" "$INIT_CLEAN"
}

setup_ak() {
  [ "$BLOCK" = /dev/block/by-name/boot_b ] && [ "$INITBLOCK" = /dev/block/by-name/init_boot_b ] ||
    halt48 TARGET
  no_legacy418
  manager412a
  exec 9</data/adb/ksud || halt48 LOCK_OPEN
  # mksh closes fd 9 on exec. The child sees the same open file on stdin.
  # The parent keeps fd 9 open for the entire transaction.
  flock -n 0 <&9 || halt48 BUSY
  ota48
  devboot48=$(readlink -f "$BLOCK") && devinit48=$(readlink -f "$INITBLOCK") || halt48 RESOLVE
  readonly devboot48 devinit48
  baseline418
  say48 "B: #354 verified. OTA #37 init_boot verified (read only)."
}

# The directory is created under ksud's per-run workspace with umask 077.
# Check the physical path on every reopen. As in R4.8, running root is trusted.
backup_dir410() {
  [ "$AKHOME" = "$POSTINSTALL/tmp/anykernel" ] && [ "$AKHOME" = "$(pwd -P)" ] &&
    [ "$AKHOME" = "$(readlink -f "$AKHOME")" ] && [ ! -L "$AKHOME" ] &&
    [ "$(stat -Lc '%u:%a' "$AKHOME")" = 0:700 ] || halt48 BACKUP_DIRECTORY
}

# Return the device and inode in observed_id410. Compare as strings to avoid
# narrowing a device number or inode to the shell's arithmetic word size.
backup_stat410() {
  backup_dir410
  [ -f "$1" ] && [ ! -L "$1" ] || halt48 BACKUP_META
  meta410=$(stat -c '%u:%a:%h:%s:%d:%i' "$1") || halt48 BACKUP_META
  case "$meta410" in
    "0:600:1:$2:"*) observed_id410=${meta410#*:*:*:*:} ;;
    *) halt48 BACKUP_META ;;
  esac
  case "$observed_id410" in
    *[!0-9:]*|:*|*:|*:*:*) halt48 BACKUP_META ;;
    *:*) ;;
    *) halt48 BACKUP_META ;;
  esac
}

verify_backup410() {
  backup_stat410 "$1" "$2"
  [ "$observed_id410" = "$4" ] || halt48 BACKUP_ID
  [ "$(digest48 "$1")" = "$3" ] || halt48 BACKUP_HASH
  backup_stat410 "$1" "$2"
  [ "$observed_id410" = "$4" ] || halt48 BACKUP_ID
}

# Android 17 Toybox advertises excl but rejects it. mktemp creates a unique
# file, then dd must open that file without creating or truncating a path.
dump_boot() {
  backup_dir410
  prior418=$(mktemp "$AKHOME/prior-boot.XXXXXX") || halt48 BACKUP_CREATE
  case "$prior418" in "$AKHOME/prior-boot."??????) ;; *) halt48 BACKUP_PATH ;; esac
  case "${prior418##*.}" in *[!a-zA-Z0-9]*) halt48 BACKUP_PATH ;; esac
  backup_stat410 "$prior418" 0
  prior_id418=$observed_id410
  readonly prior418 prior_id418
  dd if="$devboot48" of="$prior418" bs=1048576 conv=nocreat,notrunc,fsync status=none ||
    halt48 BACKUP_BOOT
  verify_prior418
}

verify_prior418() {
  verify_backup410 "$prior418" 100663296 "$BOOT_OLD" "$prior_id418"
}

# The output cannot be selected by the caller. Even repair can target only boot_b.
transfer418() {
  case "$1" in "$BOOTIMG"|"$prior418") ;; *) halt48 INPUT ;; esac
  nodes48
  dd if="$1" of="$devboot48" bs=1048576 conv=nocreat,notrunc,fsync status=none &&
    [ "$(digest48 "$devboot48")" = "$2" ]
}

repair418() {
  say48 "ERROR $1. Checking boot_b. Do not reboot."
  nodes48
  if [ "$(digest48 "$devboot48")" = "$BOOT_OLD" ]; then halt48 "$1 unchanged"; fi
  ota48
  verify_prior418
  transfer418 "$prior418" "$BOOT_OLD" || halt48 "$1 REPAIR_FAILED DO_NOT_REBOOT"
  halt48 "$1 PRIOR_BYTES_RESTORED DO_NOT_REBOOT"
}

write_boot() {
  permit418=/data/adb/ksu/dodge-356-r418.allow
  baseline418
  verify_prior418
  if [ ! -e "$permit418" ] && [ ! -L "$permit418" ]; then
    say48 "R418 CHECK_OK | NO_FLASH | no authorisation | intentional exit 20"
    exit 20
  fi
  [ -f "$permit418" ] && [ ! -L "$permit418" ] &&
    [ "$(stat -Lc '%u:%g:%a:%h' "$permit418")" = 0:0:600:1 ] || halt48 AUTH_FILE
  id418=$(cat /proc/sys/kernel/random/boot_id) || halt48 START_ID
  [ "${#id418}" = 36 ] || halt48 START_ID
  printf '%s\n' "DODGE-356-BOOT-B-AND-REPAIR $zip48 $id418 $BOOT_OLD $BOOT_NEW $INIT_CLEAN" > expected ||
    halt48 AUTH_STAGE
  cmp -s expected "$permit418" || halt48 AUTH_BINDING
  baseline418
  verify_prior418
  [ ! -e consumed ] && [ ! -L consumed ] && mv "$permit418" consumed && cmp -s expected consumed &&
    [ ! -e "$permit418" ] && [ ! -L "$permit418" ] || halt48 AUTH_CONSUME

  # Fail closed if anything changed while consuming. Never replace the permit.
  baseline418
  [ ! -e "$permit418" ] && [ ! -L "$permit418" ] || halt48 AUTH_REAPPEARED
  verify_prior418
  ota48
  nodes48
  same48 "$devboot48" "$BOOT_OLD"
  same48 "$devinit48" "$INIT_CLEAN"
  transfer418 "$BOOTIMG" "$BOOT_NEW" || repair418 BOOT_WRITE
  nodes48
  if [ "$(digest48 "$devinit48")" != "$INIT_CLEAN" ]; then repair418 INIT_CHANGED; fi
  same48 "$devboot48" "$BOOT_NEW"
  controls418
  ota48
  say48 "R418 BOOT_READBACK_OK | boot_b #356 | init_boot_b CLEAN37 untouched | no reboot"
}
