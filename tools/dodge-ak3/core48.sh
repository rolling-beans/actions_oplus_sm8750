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

setup_ak() {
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
  case "$initial48" in
    "$INIT_LKM") say48 "B: known LKM on disk. Plan clean init_boot first." ;;
    "$INIT_CLEAN") say48 "B: already clean. No init_boot write." ;;
    *) halt48 UNKNOWN_INIT ;;
  esac
  say48 "B: stock boot, OTA clear, package hashes OK."
}

dump_boot() {
  # ksud owns this temporary directory. These are transient repair copies,
  # never the independent recovery path for an Android boot failure.
  dd if="$devboot48" of=prior-boot bs=1048576 conv=excl status=none || halt48 BACKUP_BOOT
  regular48 prior-boot 100663296 "$BOOT_OLD"
  dd if="$devinit48" of=prior-init bs=1048576 conv=excl status=none || halt48 BACKUP_INIT
  regular48 prior-init 8388608 "$initial48"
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
  regular48 "$4" "$5" "$3"
  transfer48 "$4" "$2" "$3" || halt48 "$1 REPAIR_FAILED DO_NOT_REBOOT"
  halt48 "$1 PRIOR_BYTES_RESTORED DO_NOT_REBOOT"
}

write_boot() {
  # No input is accepted from UI text, slot overrides, ZIP extras or shared storage.
  # Approval is an external, root-only, one-use record for this boot and this ZIP.
  permit48=/data/adb/ksu/dodge-354.allow
  if [ ! -e "$permit48" ] && [ ! -L "$permit48" ]; then
    say48 "R48 CHECK_OK | NO_FLASH | no authorisation | intentional exit 20"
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
  [ ! -e consumed ] && mv "$permit48" consumed && cmp -s expected consumed &&
    [ ! -e "$permit48" ] || halt48 AUTH_CONSUME

  if [ "$initial48" != "$INIT_CLEAN" ]; then
    regular48 "$AKHOME/init_boot.img" 8388608 "$INIT_CLEAN"
    transfer48 "$AKHOME/init_boot.img" "$devinit48" "$INIT_CLEAN" ||
      repair48 INIT_WRITE "$devinit48" "$initial48" prior-init 8388608
    say48 "B: clean init_boot read back OK. No reboot."
  fi
  ota48
  nodes48
  same48 "$devinit48" "$INIT_CLEAN"
  same48 "$devboot48" "$BOOT_OLD"
  regular48 "$BOOTIMG" 100663296 "$BOOT_NEW"
  transfer48 "$BOOTIMG" "$devboot48" "$BOOT_NEW" ||
    repair48 BOOT_WRITE "$devboot48" "$BOOT_OLD" prior-boot 100663296
  nodes48
  if [ "$(digest48 "$devinit48")" != "$INIT_CLEAN" ]; then
    repair48 INIT_CHANGED "$devboot48" "$BOOT_OLD" prior-boot 100663296
  fi
  same48 "$devboot48" "$BOOT_NEW"
  ota48
  say48 "R48 PAIR_READBACK_OK | B | await separate boot decision"
}
