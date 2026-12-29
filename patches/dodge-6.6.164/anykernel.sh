### AnyKernel3 · osm0sis / palazik · Dodge crDroid 13.2 #37
properties() { '
kernel.string=Dodge 6.6.164 · crDroid 13.2 #37
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
device.name1=OP5D0DL1
device.name2=dodge
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; }

BLOCK=/dev/block/by-name/boot
IS_SLOT_DEVICE=1
RAMDISK_COMPRESSION=auto
PATCH_VBMETA_FLAG=0
NO_MAGISK_CHECK=1
SLOT_SELECT=current

# Managers may supply a slot argument, override the slot property, or do both.
# Let AK3 select the block and require its final result to match an explicit choice.
requested=${DODGE_REQUESTED_SLOT:-}
case "$requested:$(getprop ro.boot.slot_suffix)" in
  a:_b|_a:_b|b:_a|_b:_a) SLOT_SELECT=inactive ;;
esac
. tools/ak3-core.sh

case "$SLOT" in _a) index=0 ;; _b) index=1 ;; *) abort "Unknown slot" ;; esac
case "$requested" in
  ""|"$SLOT"|"${SLOT#_}") ;;
  *) abort "Slot selection mismatch" ;;
esac
[ "$BLOCK" = "/dev/block/by-name/boot$SLOT" ] || abort "Unexpected boot target"
[ -f Image ] && [ ! -L Image ] && sha256sum -c Image.sha256 || abort "Invalid kernel Image"

slot_ready() {
  [ ! -e /postinstall/tmp ] && [ -f /metadata/ota/state ] &&
    [ ! -s /metadata/ota/state ] && [ ! -e /metadata/ota/snapshot-boot ] ||
    abort "OTA state unknown or active"
  snaps=$(ls -A /metadata/ota/snapshots) && [ -z "$snaps" ] || abort "Pending snapshots"
  # Read-only IBootControl.isSlotBootable on this Android 17 ROM.
  reply=$(timeout 8 /system/bin/service call android.hardware.boot.IBootControl/default 6 i32 "$index") &&
    printf '%s\n' "$reply" | awk 'NR==1 && NF==5 && $1=="Result:" && $2=="Parcel(" &&
      $3=="00000000" && $4=="00000001" && $5 ~ /[)]$/ {ok=1}
      END {exit !(NR==1 && ok==1)}' || abort "Slot $SLOT is unbootable or status unavailable"
}

partition() {
  local name path node meta sum
  name="$1$SLOT"
  path="/dev/block/by-name/$name"
  node=$(readlink -f "$path") && [ -b "$node" ] || abort "Missing $name"
  meta="/sys/class/block/${node##*/}"
  [ "$(grep '^PARTNAME=' "$meta/uevent")" = "PARTNAME=$name" ] &&
    [ "$(cat "$meta/size")" = "$(($2 / 512))" ] || abort "Wrong partition or size for $name"
  if [ -n "$3" ]; then
    sum=$(sha256sum "$node") && [ "${sum%% *}" = "$3" ] ||
      abort "$name differs from clean crDroid 13.2 #37"
  fi
}
clean_init() {
  partition init_boot 8388608 8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07
}

ui_print "Checking crDroid 13.2 #37 on slot $SLOT"
[ "$(getprop ro.crdroid.device)" = dodge ] && [ "$(getprop ro.crdroid.display.version)" = v13.2-20261222 ] &&
  [ "$(getprop ro.build.version.incremental)" = 37 ] || abort "Expected crDroid 13.2 #37"
slot_ready
clean_init
partition vendor_boot 100663296 2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed
partition dtbo 25165824 6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d
partition vbmeta 65536 8541a84de20e6e8834e92730fd7c7edd82e9ffb24fbeb2fe1cadfaf7324a74f7
partition boot 100663296
split_boot
[ "$(wc -c < "$BOOTIMG")" -eq 100663296 ] &&
  [ "$(head -c 8 "$BOOTIMG")" = 'ANDROID!' ] &&
  [ "$(od -An -tx1 -j12 -N4 "$BOOTIMG" | tr -d '[:space:]')" = 00000000 ] &&
  [ "$(od -An -tx1 -j40 -N4 "$BOOTIMG" | tr -d '[:space:]')" = 04000000 ] &&
  [ ! -s "$SPLITIMG/ramdisk.cpio" ] && [ -s "$SPLITIMG/kernel" ] ||
  abort "Expected Android boot v4 with separate init_boot"
slot_ready
partition boot 100663296
clean_init
ui_print "Repacking and writing boot$SLOT only"
# split_boot sets a dump block size. Use AK3's streaming writer without the
# separate whole-partition zeroing pass of its CUSTOMDD path.
CUSTOMDD=""
flash_boot
sync
size=$(wc -c < boot-new.img) && [ "$size" -gt 4096 ] && [ "$size" -le 100663296 ] &&
  expect=$(sha256sum boot-new.img) && actual=$(head -c "$size" "$BLOCK" | sha256sum) &&
  [ "${actual%% *}" = "${expect%% *}" ] || abort "Boot readback failed. Do not reboot"
clean_init
ui_print "Verified boot$SLOT and clean init_boot$SLOT"
