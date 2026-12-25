#!/bin/sh
# Host simulation only, never distributed in the candidate.
[ -f /model-only/isolated ] && [ -f /dev/block/b ] && [ -f /dev/block/i ] || exit 90
case ${0##*/} in
  id) echo 0 ;;
  uname) echo 6.6.164-4k-g8dc24ab4282d ;;
  getenforce) if [ "$CASE" = permissive ];then echo Permissive;else echo Enforcing;fi ;;
  getprop)
    case "$1" in
      ro.crdroid.device) if [ "$CASE" = wrong_rom ];then echo wrong;else echo dodge;fi ;;
      ro.product.device) echo OP5D0DL1 ;;
      ro.crdroid.display.version) echo v13.2-20261222 ;;
      ro.crdroid.build.version) echo 13.2 ;;
      ro.build.version.sdk|ro.build.version.incremental) echo 37 ;;
      vendor.all.modules.ready|sys.boot_completed) echo 1 ;;
      ro.boot.slot_suffix) echo _b ;;
      *) exit 91 ;;
    esac ;;
  service)
    [ "$1 $2" = "call android.hardware.boot.IBootControl/default" ] || exit 92
    echo "$3" >> /model-only/getters
    case "$3:$4:$5" in
      1::|2::|6:i32:1|7:i32:1) value=1 ;;
      3::) value=2 ;;
      4::) value=0 ;;
      *) exit 93 ;;
    esac
    case "$CASE:$3" in
      hal_error:1) echo 'Result: Parcel( 00000001 00000001 error)'; exit 0 ;;
      wrong_next:1|spoofed_b:2|unbootable:6|unsuccessful:7) value=0 ;;
      change:1) if [ -f /model-only/log ];then value=0;fi ;;
      merging:4) value=2 ;;
    esac
    printf "Result: Parcel(\\t00000000 0000000%s   '........')\\n" "$value" ;;
  stat)
    case "$2:$3" in
      %u:%g:%a:/data/adb/ksu) echo 0:0:700 ;;
      %u:%a:/data/adb/ksu/anykernel3-*) echo 0:700 ;;
      %u:%g:%a:%h:/data/adb/ksu/dodge-354.allow)
        if [ "$CASE" = bad_mode ];then echo 0:0:666:1;else echo 0:0:600:1;fi ;;
      %F:/dev/block/[bi]) echo 'block device' ;;
      %t:/dev/block/[bi]) echo 103 ;;
      %T:/dev/block/b) echo 22 ;;
      %T:/dev/block/i) echo 33 ;;
      *) exec /usr/bin/stat "$@" ;;
    esac ;;
  blockdev)
    case "$1:$2" in
      --getsize64:/dev/block/b) if [ "$CASE" = size ];then echo 8388608;else echo 100663296;fi ;;
      --getsize64:/dev/block/i) echo 8388608 ;;
      --getro:/dev/block/[bi]) if [ "$CASE" = readonly ];then echo 1;else echo 0;fi ;;
      *) exit 94 ;;
    esac ;;
  sha256sum)
    case "$1" in
      /dev/block/by-name/recovery_b) echo 1e9d0550213855de37a52aa1be099526b2143bd92cc6a1140392c866cd619d5a ;;
      /dev/block/by-name/dtbo_b) echo 6505d772d33b22e77dc23de683e180b7ed88462cbaaa1b06f0d462138ff1f69d ;;
      /dev/block/by-name/vendor_boot_b) echo 2dcff2d12649e9f5dd02728f9e4f948c412ca69d145e85c017017804557e3bed ;;
      /dev/block/by-name/vbmeta_b)
        if [ "$CASE" = vbmeta ];then echo changed;else echo 8541a84de20e6e8834e92730fd7c7edd82e9ffb24fbeb2fe1cadfaf7324a74f7;fi ;;
      /data/adb/ksud)
        if [ "$CASE" = daemon ];then echo changed;else echo 19945274734af308897f1872f634bb49dc0caf42c450c4b9ec838cad4ce7cb06;fi ;;
      /dev/block/b|prior-boot|/dev/block/i|prior-init)
        value=$(/usr/bin/sha256sum "$1") || exit 95
        case ${value%% *} in
          "$MODEL_BOOT") echo "$STOCK_BOOT" ;;
          "$MODEL_LKM") echo "$STOCK_LKM" ;;
          *) echo "$value" ;;
        esac ;;
      *) exec /usr/bin/sha256sum "$@" ;;
    esac ;;
  dd)
    case "$2" in
      of=prior-boot|of=prior-init)
        [ "$CASE" != full ] || exit 96
        exec /usr/bin/dd "$@" ;;
      of=/dev/block/i) label=i ;;
      of=/dev/block/b) label=b ;;
      *) exit 97 ;;
    esac
    [ "$4" = conv=nocreat,notrunc,fsync ] || exit 98
    [ ! -e /data/adb/ksu/dodge-354.allow ] && [ -f consumed ] || exit 99
    case "$1" in if=prior-*) label="r$label";;esac
    echo "$label" >> /model-only/log
    case "$CASE:$label" in
      refuse:i|both:rb) exit 72 ;;
      partial_init:i|partial_boot:b|both:b)
        /usr/bin/dd "$@" count=1 && exit 73; exit 74 ;;
      short_ok:b) exec /usr/bin/dd "$@" count=1 ;;
      broken_init:b)
        /usr/bin/dd "$@" && printf '?' | /usr/bin/dd of=/dev/block/i bs=1 conv=notrunc status=none; exit $? ;;
    esac
    exec /usr/bin/dd "$@" ;;
  *) exit 100 ;;
esac
