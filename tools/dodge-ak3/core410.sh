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
  [ "$(blockdev --getro "$2")" = 0 ] || halt48 READ_ONLY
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

# Never interpret a pending R4.8 approval in a new installer.
no_legacy410() {
  [ ! -e /data/adb/ksu/dodge-354.allow ] && [ ! -L /data/adb/ksu/dodge-354.allow ] ||
    halt48 LEGACY_AUTH
}

hex410() {
  [ "${#1}" = 64 ] || return 1
  case "$1" in *[!0-9a-f]*) return 1 ;; esac
}

setup_ak() {
  no_legacy410
  [ "$(file_getprop anykernel.sh do.devicecheck)" = 1 ] || halt48 DEVICE_POLICY
  [ "$(getprop ro.crdroid.device)" = dodge ] && [ "$(getprop ro.product.device)" = OP5D0DL1 ] &&
    [ "$(getprop ro.crdroid.display.version)" = v13.2-20261222 ] &&
    [ "$(getprop ro.crdroid.build.version)" = 13.2 ] &&
    [ "$(getprop ro.build.version.sdk)" = 37 ] &&
    [ "$(getprop ro.build.version.incremental)" = 37 ] || halt48 ROM
  [ "$(uname -r)" = 6.6.164-4k-g8dc24ab4282d ] &&
    [ "$(getprop sys.boot_completed)" = 1 ] && [ "$(getprop vendor.all.modules.ready)" = 1 ] ||
    halt48 STOCK_KERNEL
  grep -q '^kernelsu .* Live ' /proc/modules || halt48 EXPECTED_RUNNING_LKM
  same48 /data/adb/ksud 19945274734af308897f1872f634bb49dc0caf42c450c4b9ec838cad4ce7cb06
  exec 9</data/adb/ksud || halt48 LOCK_OPEN
  # mksh closes fd 9 on exec. The child sees the same open file on stdin.
  # The parent keeps fd 9 open for the entire transaction.
  flock -n 0 <&9 || halt48 BUSY
  ota48
  devboot48=$(readlink -f "$BLOCK") && devinit48=$(readlink -f "$INITBLOCK") || halt48 RESOLVE
  nodes48
  same48 /dev/block/by-name/vbmeta_b 8541a84de20e6e8834e92730fd7c7edd82e9ffb24fbeb2fe1cadfaf7324a74f7
  same48 /dev/block/by-name/recovery_b 1e9d0550213855de37a52aa1be099526b2143bd92cc6a1140392c866cd619d5a
  same48 /dev/block/by-name/vendor_boot_b 2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed
  same48 /dev/block/by-name/dtbo_b 6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d
  regular48 "$BOOTIMG" 100663296 "$BOOT_NEW"
  regular48 "$AKHOME/init_boot.img" 8388608 "$INIT_CLEAN"
  same48 "$devboot48" "$BOOT_OLD"
  initial48=$(digest48 "$devinit48") || halt48 INIT_READ
  hex410 "$initial48" && hex410 "$INIT_LKM_BIND" || halt48 INIT_BIND
  if [ "$initial48" = "$INIT_CLEAN" ]; then
    say48 "B: already clean. No init_boot write."
  else
    # Compare a domain-separated digest. Do not expose the private partition
    # digest in the public package or print it to the manager log.
    bind410=$(printf 'dodge-r410:%s' "$initial48" | sha256sum) || halt48 INIT_BIND
    bind410=${bind410%% *}
    hex410 "$bind410" || halt48 INIT_BIND
    [ "$bind410" = "$INIT_LKM_BIND" ] || halt48 UNKNOWN_INIT
    say48 "B: known LKM on disk. Plan clean init_boot first."
  fi
  say48 "B: stock boot, OTA clear, package hashes OK."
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
make_backup410() {
  backup_dir410
  copy410=$(mktemp "$AKHOME/prior-$1.XXXXXX") || halt48 BACKUP_CREATE
  case "$copy410" in
    "$AKHOME/prior-$1."??????) ;;
    *) halt48 BACKUP_PATH ;;
  esac
  case "${copy410##*.}" in *[!a-zA-Z0-9]*) halt48 BACKUP_PATH ;; esac
  backup_stat410 "$copy410" 0
  copy_id410=$observed_id410
  dd if="$2" of="$copy410" bs=1048576 conv=nocreat,notrunc,fsync status=none ||
    halt48 "$5"
  verify_backup410 "$copy410" "$3" "$4" "$copy_id410"
}

check_pair410() {
  [ "$prior_boot_id410" != "$prior_init_id410" ] || halt48 BACKUP_ID
  verify_backup410 "$prior_boot410" 100663296 "$BOOT_OLD" "$prior_boot_id410"
  verify_backup410 "$prior_init410" 8388608 "$initial48" "$prior_init_id410"
}

dump_boot() {
  # These copies are for bounded repair in this process only.
  make_backup410 boot "$devboot48" 100663296 "$BOOT_OLD" BACKUP_BOOT
  prior_boot410=$copy410
  prior_boot_id410=$copy_id410
  make_backup410 init "$devinit48" 8388608 "$initial48" BACKUP_INIT
  prior_init410=$copy410
  prior_init_id410=$copy_id410
  check_pair410
}

transfer48() {
  dd if="$1" of="$2" bs=1048576 conv=nocreat,notrunc,fsync status=none &&
    [ "$(digest48 "$2")" = "$3" ]
}

# A single bounded repair of the affected partition only. No fallback to A.
repair48() {
  say48 "ERROR $1. Checking previous contents. Do not reboot."
  nodes48
  if [ "$(digest48 "$2")" = "$3" ]; then halt48 "$1 unchanged"; fi
  ota48
  nodes48
  case "$4" in
    "$prior_boot410") verify_backup410 "$4" "$5" "$3" "$prior_boot_id410" ;;
    "$prior_init410") verify_backup410 "$4" "$5" "$3" "$prior_init_id410" ;;
    *) halt48 BACKUP_PATH ;;
  esac
  transfer48 "$4" "$2" "$3" || halt48 "$1 REPAIR_FAILED DO_NOT_REBOOT"
  halt48 "$1 PRIOR_BYTES_RESTORED DO_NOT_REBOOT"
}

write_boot() {
  # No input is accepted from UI text, slot overrides, ZIP extras or shared storage.
  # Approval is an external, root-only, one-use record for this boot and this ZIP.
  no_legacy410
  permit48=/data/adb/ksu/dodge-354-r410.allow
  if [ ! -e "$permit48" ] && [ ! -L "$permit48" ]; then
    say48 "R410 CHECK_OK | NO_FLASH | no authorisation | intentional exit 20"
    # Nonzero status avoids the manager's optional successful-install ksud refresh.
    exit 20
  fi
  [ -f "$permit48" ] && [ ! -L "$permit48" ] &&
    [ "$(stat -Lc '%u:%g:%a:%h' "$permit48")" = 0:0:600:1 ] || halt48 AUTH_FILE
  id48=$(cat /proc/sys/kernel/random/boot_id) || halt48 START_ID
  [ "${#id48}" = 36 ] || halt48 START_ID
  printf '%s\n' "DODGE-354-B-PAIR-AND-REPAIR $zip48 $id48 $initial48" > expected || halt48 AUTH_STAGE
  cmp -s expected "$permit48" || halt48 AUTH_BINDING
  same48 "$ZIPFILE" "$zip48"
  ota48
  nodes48
  same48 "$devboot48" "$BOOT_OLD"
  same48 "$devinit48" "$initial48"
  check_pair410
  no_legacy410
  [ ! -e consumed ] && [ ! -L consumed ] && mv "$permit48" consumed && cmp -s expected consumed &&
    [ ! -e "$permit48" ] && [ ! -L "$permit48" ] || halt48 AUTH_CONSUME

  if [ "$initial48" != "$INIT_CLEAN" ]; then
    regular48 "$AKHOME/init_boot.img" 8388608 "$INIT_CLEAN"
    transfer48 "$AKHOME/init_boot.img" "$devinit48" "$INIT_CLEAN" ||
      repair48 INIT_WRITE "$devinit48" "$initial48" "$prior_init410" 8388608
    say48 "B: clean init_boot read back OK. No reboot."
  fi
  ota48
  nodes48
  same48 "$devinit48" "$INIT_CLEAN"
  same48 "$devboot48" "$BOOT_OLD"
  regular48 "$BOOTIMG" 100663296 "$BOOT_NEW"
  transfer48 "$BOOTIMG" "$devboot48" "$BOOT_NEW" ||
    repair48 BOOT_WRITE "$devboot48" "$BOOT_OLD" "$prior_boot410" 100663296
  nodes48
  if [ "$(digest48 "$devinit48")" != "$INIT_CLEAN" ]; then
    repair48 INIT_CHANGED "$devboot48" "$BOOT_OLD" "$prior_boot410" 100663296
  fi
  same48 "$devboot48" "$BOOT_NEW"
  ota48
  say48 "R410 PAIR_READBACK_OK | B | await separate boot decision"
}
