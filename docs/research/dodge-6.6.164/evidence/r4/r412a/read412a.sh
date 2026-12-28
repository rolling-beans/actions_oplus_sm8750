#!/system/bin/sh
# R4.12a. Only reads. No archive member is evaluated, sourced or installed.
# Run on the #37 phone as root before and after the separately approved check.
PATH=/system/bin
export PATH
set -f
stop49() { printf 'R412A STOP %s\n' "$1"; exit 1; }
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
        *dodge-354.allow*|*dodge-354-r410.allow*|*dodge-354-r412a.allow*) stop49 PERMIT ;;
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
[ "$(uname -r)" = 6.6.164-4k-g8dc24ab4282d ] &&
  [ "$(getprop sys.boot_completed)" = 1 ] &&
  [ "$(getprop vendor.all.modules.ready)" = 1 ] &&
  grep -q '^kernelsu .* Live ' /proc/modules || stop49 KERNEL
state49
zip49=${1:-/storage/emulated/0/Download/Dodge-6.6.164-354-R4.12a-AnyKernel3-B-TEST.zip}
case "$zip49" in /*) ;; *) stop49 PATH ;; esac
pin49=556d905eb1b708dc4e5dc1312307717bb8eeed2878ff16dfb7e1b1b0a4bf8d5c
[ -f "$zip49" ] && [ ! -L "$zip49" ] || stop49 ZIP_PATH
[ "$(digest49 "$zip49")" = "$pin49" ] || stop49 ZIP_HASH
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
# Read the public binding as data. Never print the personal init_boot digest.
data49=$(unzip -p "$zip49" anykernel.sh) || stop49 ZIP_DATA
want49=$(printf '%s\n' "$data49" | grep '^INIT_LKM_BIND=' | cut -d= -f2-) || stop49 FIELD
[ "${#want49}" = 64 ] || stop49 FIELD
case "$want49" in *[!0-9a-f]*) stop49 FIELD ;; esac
by49=/dev/block/by-name
for part49 in boot_b init_boot_b; do
    real49=$(readlink -f "$by49/$part49") || stop49 NODE
    [ "$(stat -Lc %F "$real49")" = "block device" ] &&
      [ "$(grep '^PARTNAME=' /sys/class/block/"${real49##*/}"/uevent)" = "PARTNAME=$part49" ] ||
        stop49 PARTNAME
    got49=$(digest49 "$real49") || stop49 READ
    case "$part49" in
        boot_b) [ "$got49" = d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e ] ||
                    stop49 BOOT ;;
        init_boot_b)
            [ "${#got49}" = 64 ] || stop49 READ
            case "$got49" in *[!0-9a-f]*) stop49 READ ;; esac
            bound49=$(printf 'dodge-r410:%s' "$got49" | sha256sum) || stop49 BIND_READ
            [ "${bound49%% *}" = "$want49" ] || stop49 INIT ;;
    esac
done
# Conservative headroom, measured in KiB. No allocation.
space49=$(df -k /data) || stop49 SPACE_READ
avail49=$(printf '%s\n' "$space49" | awk 'NR>1 && $4~/^[0-9]+$/ {print $4}')
case "$avail49" in ''|*[!0-9]*) stop49 SPACE_FORMAT ;; esac
[ "$avail49" -ge 524288 ] || stop49 SPACE
[ "$(digest49 "$zip49")" = "$pin49" ] || stop49 ZIP_CHANGED
state49
printf '%s\n' 'R412A READ_OK | 37 B/B | stock boot + known LKM | APK + both ksud OK | ZIP OK | no permit'
printf '%s\n' 'READING ONLY | manager invocation and flash NOT verified'
