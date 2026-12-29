#!/system/bin/sh
# R4.22. Read-only after reboot. Require #356 in memory and on disk.
PATH=/system/bin
export PATH
set -f
[ "$#" = 0 ] && [ "$(id -u)" = 0 ] || exit 2

read_node() {
    alias_path=/dev/block/by-name/$1
    real=$(readlink -f "$alias_path") || return 1
    case "$real" in /dev/block/*) ;; *) return 1 ;; esac
    [ "$(stat -Lc %F "$real")" = "block device" ] || return 1
    uevent=/sys/class/block/${real##*/}/uevent
    [ "$(grep '^PARTNAME=' "$uevent")" = "PARTNAME=$1" ] || return 1
    major=$(stat -Lc %t "$real") && minor=$(stat -Lc %T "$real") || return 1
    case "$major:$minor" in :*|*:|*[!0-9a-fA-F:]*) return 1 ;; esac
    [ "$(grep '^MAJOR=' "$uevent")" = "MAJOR=$((0x$major))" ] &&
      [ "$(grep '^MINOR=' "$uevent")" = "MINOR=$((0x$minor))" ] || return 1
    [ "$2" = - ] || [ "$(blockdev --getsize64 "$real")" = "$2" ] || return 1
    sum=$(sha256sum "$real") || return 1
    sum=${sum%% *}
    [ "${#sum}" = 64 ] && [ "$(readlink -f "$alias_path")" = "$real" ] || return 1
    case "$sum" in *[!0-9a-f]*) return 1 ;; esac
    case "$1:$sum" in
      boot_b:d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e) echo STOCK37 ;;
      boot_b:93792196dd016f0c4a2460a11e92a6848215975418c5d8a21e7e80f900c32a17) echo TEST356 ;;
      boot_b:03c58ef0f454f864abaed616e3d05b39c442d386193590490c5fc6f404ebb749) echo TEST354 ;;
      init_boot_b:8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07) echo CLEAN37 ;;
      init_boot_b:*) echo UNKNOWN ;;
      vbmeta_b:8541a84de20e6e8834e92730fd7c7edd82e9ffb24fbeb2fe1cadfaf7324a74f7|\
      vendor_boot_b:2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed|\
      dtbo_b:6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d|\
      recovery_b:1e9d0550213855de37a52aa1be099526b2143bd92cc6a1140392c866cd619d5a) echo MATCH ;;
      *) echo UNKNOWN ;;
    esac
}
b=$(read_node boot_b 100663296) || b=ERROR
i=$(read_node init_boot_b 8388608) || i=ERROR
printf 'boot_b=%s init_boot_b=%s\n' "$b" "$i"
extras=yes
for part in vbmeta_b vendor_boot_b dtbo_b recovery_b; do
    result=$(read_node "$part" -) || result=ERROR
    printf '%s=%s\n' "$part" "$result"
    [ "$result" = MATCH ] || extras=no
done
# Context errors must not suppress the previous six observations.
(
stop49() { printf 'R422 STOP %s\n' "$1"; exit 1; }
digest49() {
    line49=$(sha256sum "$1") || return 1
    printf '%s\n' "${line49%% *}"
}
no_permit49() {
    root49=/data/adb/ksu
    [ -d "$root49" ] && [ ! -L "$root49" ] &&
      [ "$(stat -Lc '%u:%g:%a' "$root49")" = 0:0:700 ] || stop49 KSU_DIR
    names49=$(ls -A "$root49") || stop49 DIR_READ
    case "$names49" in
        *dodge-354.allow*|*dodge-354-r410.allow*|*dodge-354-r412a.allow*|*dodge-356*.allow*) stop49 PERMIT ;;
        *anykernel3-*) stop49 MANAGER_WORKSPACE ;;
    esac
    for marker49 in "$root49/dodge-354.allow" "$root49/dodge-354-r410.allow" "$root49/dodge-354-r412a.allow"; do
        [ ! -L "$marker49" ] && [ ! -e "$marker49" ] || stop49 PERMIT
    done
}
# Only the read methods verified on this ROM in R4.1 and R4.8.
hal49() {
    expect49=$1
    shift
    case "$*" in 1|2|3|4|"6 i32 1"|"7 i32 1") ;; *) stop49 GETTER ;; esac
    reply49=$(timeout 8 service call android.hardware.boot.IBootControl/default "$@") ||
        stop49 HAL_CALL
    printf '%s\n' "$reply49" | awk -v ref="0000000$expect49" '
        NR==1 && NF==5 && $1=="Result:" && $2=="Parcel(" &&
        $3=="00000000" && length($3)==8 && ("v" $4)==("v" ref) && $5 ~ /[)]$/ {ok=1}
        END {exit !(NR==1 && ok==1)}' || stop49 "HAL_$1"
}
state49() {
    no_permit49
    [ "$(getprop ro.boot.slot_suffix)" = _b ] &&
      [ "$(grep '^androidboot[.]slot_suffix' /proc/bootconfig)" = 'androidboot.slot_suffix = "_b"' ] ||
        stop49 SLOT
    hal49 1 1
    hal49 1 2
    hal49 2 3
    hal49 0 4
    hal49 1 6 i32 1
    hal49 1 7 i32 1
    [ -f /metadata/ota/state ] && [ ! -s /metadata/ota/state ] || stop49 OTA_STATE
    listing49=$(ls -A /metadata/ota) || stop49 OTA_DIRECTORY
    case "$listing49" in *snapshot-boot*) stop49 SNAPSHOT_BOOT ;; esac
    snaps49=$(ls -A /metadata/ota/snapshots) || stop49 SNAPSHOT_DIRECTORY
    [ -z "$snaps49" ] && [ ! -e /postinstall/tmp ] || stop49 SNAPSHOTS
    misc49=$(od -An -tx1 -j32768 -N7 /dev/block/by-name/misc) || stop49 MISC_READ
    [ "$(printf '%s' "$misc49" | tr -d '[:space:]')" = 02b00a74560001 ] || stop49 MISC
}
[ "$#" -le 2 ] || stop49 ARGUMENTS
[ "$(id -u)" = 0 ] && [ "$(getenforce)" = Enforcing ] || stop49 CONTEXT
[ "$(getprop ro.product.device)" = OP5D0DL1 ] &&
  [ "$(getprop ro.crdroid.device)" = dodge ] &&
  [ "$(getprop ro.crdroid.display.version)" = v13.2-20261222 ] &&
  [ "$(getprop ro.build.version.sdk)" = 37 ] &&
  [ "$(getprop ro.build.version.incremental)" = 37 ] || stop49 ROM
[ "$(uname -r)" = 6.6.164-palaziks-ShiftPorts ] &&
  [ "$(getprop sys.boot_completed)" = 1 ] &&
  [ "$(getprop vendor.all.modules.ready)" = 1 ] &&
  [ "$(awk '$1=="kernelsu" {n++} END {print n+0}' /proc/modules)" = 0 ] || stop49 KERNEL
state49
daemon49=7535cd850f46aac2be6fa42323019077c463261244520488a19cdb4636d067b8
[ "$(digest49 /data/adb/ksud)" = "$daemon49" ] ||
    stop49 DAEMON
# BakaSU KsuCli.kt runs a file from the APK's nativeLibraryDir.
# A package name alone is insufficient. Never invoke either copy of ksud.
pkg49=${2:-com.resukisu.resukisu}
case "$pkg49" in ''|.*|*[!a-zA-Z0-9._]*|*..*) stop49 PACKAGE ;; esac
details49=$(pm list packages --show-versioncode "$pkg49") || stop49 PM
printf '%s\n' "$details49" | grep -Fxq "package:$pkg49 versionCode:35354" || stop49 APP_VERSION
base49=$(pm path "$pkg49") || stop49 APP_PATH
printf '%s\n' "$base49" | awk '
  NR==1 && /^package:\/data\/app\/[^[:space:]]+\/base[.]apk$/ {ok=1}
  END {exit !(NR==1 && ok==1)}' || stop49 APP_PATH
apk49=${base49#package:}
[ -f "$apk49" ] && [ ! -L "$apk49" ] || stop49 APP_LAYOUT
[ "$(digest49 "$apk49")" = 738d8625a65ae5a907423805382615082015b0f361b368804944da1fdb2d0fe0 ] || stop49 APP_HASH
native49=${apk49%/*}/lib/arm64/libksud.so
[ -f "$native49" ] && [ ! -L "$native49" ] && [ "$(digest49 "$native49")" = "$daemon49" ] || stop49 APP_KSUD
cache49=/data/user/0/$pkg49/cache/anykernel3.zip
[ ! -e "$cache49" ] && [ ! -L "$cache49" ] || stop49 MANAGER_CACHE
# Conservative headroom, measured in KiB. No allocation.
space49=$(df -k /data) || stop49 SPACE_READ
avail49=$(printf '%s\n' "$space49" | awk 'NR>1 && $4~/^[0-9]+$/ {print $4}')
case "$avail49" in ''|*[!0-9]*) stop49 SPACE_FORMAT ;; esac
[ "$avail49" -ge 524288 ] || stop49 SPACE
state49
[ "$(uname -r)" = 6.6.164-palaziks-ShiftPorts ] || stop49 RELEASE
[ "$(digest49 /sys/kernel/notes)" = de7fd78453b5d2b79401772b281cc70f48e3ea536302701ba76e1597384460f7 ] || stop49 NOTES
[ "$(digest49 /sys/kernel/btf/vmlinux)" = 26132b7973a688ca851e6ecd38a4e028482fe615061d0b8122154a2304c11ca6 ] || stop49 BTF
# Verify the GNU note as well as the hash of the complete sequence.
set -o pipefail
note422=$(od -An -tx1 -v /sys/kernel/notes | tr -d '[:space:]') || stop49 GNU_NOTE_READ
case "$note422" in
    *040000001400000003000000474e5500803e30acc5852e1b1715e9ad7ff46ebec97475e1) ;;
    *) stop49 GNU_BUILD_ID ;;
esac
config422=$(gzip -dc /proc/config.gz | sha256sum) || stop49 CONFIG_READ
[ "${config422%% *}" = db41b2f3e4abf2fd8c34d3d49cbf80e128921004f84614370db8f46f3f301d02 ] || stop49 IKCONFIG
[ "$(getprop ro.crdroid.build.version)" = 13.2 ] || stop49 ROM_VERSION
) || { echo 'R422 CONTEXT_UNVERIFIED'; exit 2; }
[ "$extras" = yes ] || { echo 'R422 NON_TARGET_CHANGED_OR_UNREADABLE'; exit 2; }
if [ "$b" = TEST356 ]; then
# Boot image v4, a 4096-byte header page followed by exactly the #356 Image.
set -o pipefail
device421=/dev/block/by-name/boot_b
[ "$(od -An -tx1 -N8 "$device421" | tr -d '[:space:]')" = 414e44524f494421 ] &&
  [ "$(od -An -tu4 -j8 -N4 "$device421" | tr -d '[:space:]')" = 44763648 ] &&
  [ "$(od -An -tu4 -j40 -N4 "$device421" | tr -d '[:space:]')" = 4 ] ||
  { echo 'R422 HEADER_UNVERIFIED'; exit 2; }
payload421=$(dd if="$device421" bs=512 skip=8 count=87429 status=none | sha256sum) ||
  { echo 'R422 IMAGE_UNREADABLE'; exit 2; }
[ "${payload421%% *}" = c2fbbed9c8d3c3d1faa6897dc30fd5a27739467ca9d33f5aed95e86d74fc45ad ] ||
  { echo 'R422 IMAGE_MISMATCH'; exit 2; }
echo 'R422 IMAGE_356_OK'
fi
case "$b:$i" in
    TEST356:CLEAN37) echo 'R422 DISK_356_CLEAN37_LIVE_356_OK'; exit 0 ;;
    TEST354:CLEAN37) echo 'R422 UNEXPECTED_DISK_354_CLEAN37'; exit 12 ;;
    STOCK37:CLEAN37) echo 'R422 STOCK_WITHOUT_LKM'; exit 11 ;;
    *) echo 'R422 UNSAFE_OR_UNVERIFIED'; exit 2 ;;
esac
