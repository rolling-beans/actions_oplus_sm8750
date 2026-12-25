#!/bin/sh
# R4.10 bubblewrap-only adapters. /model-tools holds actual Linux AOSP applets.
# All sources and destinations below are ordinary files in a synthetic namespace.
[ -f /model-only/isolated ] && [ -f /dev/block/b ] && [ -f /dev/block/i ] || exit 90
[ -f /model-tools/stat ] && [ -f /model-tools/dd ] && [ -f /model-tools/mktemp ] || exit 91
swap_inode() {
    # Preserve the bytes and metadata, but ensure the old inode remains allocated.
    /usr/bin/cp -p -- "$1" ./duplicate &&
        /usr/bin/mv -- ./duplicate "$1" || exit 92
}
case ${0##*/} in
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
      %F:/dev/block/[bi]) echo 'block device' ;;
      %t:/dev/block/[bi]) echo 103 ;;
      %T:/dev/block/b) echo 22 ;;
      %T:/dev/block/i) echo 33 ;;
      *) exec /model-tools/stat "$@" ;;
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
      /dev/block/[bi]|*/prior-boot.??????|*/prior-init.??????)
        value=$(/usr/bin/sha256sum "$1") || exit 95
        case ${value%% *} in
          "$MODEL_BOOT") echo "$STOCK_BOOT" ;;
          *) echo "$value" ;;
        esac ;;
      "")
        # No private reference. Substitute only for the precise model input
        # hash of "dodge-r410:" + the hex digest of the fake LKM bytes.
        [ "$#" = 0 ] || exit 96
        value=$(/usr/bin/sha256sum) || exit 95
        if [ "${value%% *}" = "$MODEL_BIND" ]; then
          echo matched >> /model-only/bind
          case "$CASE" in
            bind_error) exit 95 ;;
            bind_mismatch) echo "$value" ;;
            *) echo "$PACKAGE_BIND  -" ;;
          esac
        else
          echo "$value"
        fi ;;
      *) exec /usr/bin/sha256sum "$@" ;;
    esac ;;
  mktemp)
    [ "$#" = 1 ] || exit 96
    case "$1" in
      "$PWD/prior-boot.XXXXXX") which=boot ;;
      "$PWD/prior-init.XXXXXX") which=init ;;
      *) exit 96 ;;
    esac
    [ "$CASE:$which" != temp_fail:boot ] || exit 96
    path=$(/model-tools/mktemp "$@") || exit 96
    printf '%s\n' "$path" > "/model-only/$which"
    case "$CASE:$which" in
      collision:boot) printf 'keep' > "$path" ;;
      wrong_path:boot) path=/data/adb/ksu/sentinel ;;
      symlink:boot) /usr/bin/ln -sf /data/adb/ksu/sentinel "$path" || exit 96 ;;
      hardlink:boot) /usr/bin/ln -f /data/adb/ksu/sentinel "$path" || exit 96 ;;
      unsafe_mode:boot) /usr/bin/chmod 644 "$path" || exit 96 ;;
      reuse_boot:init) path=$(cat /model-only/boot) || exit 96 ;;
    esac
    printf '%s\n' "$path" ;;
  dd)
    [ "$#" = 5 ] && [ "$3" = bs=1048576 ] &&
        [ "$4" = conv=nocreat,notrunc,fsync ] && [ "$5" = status=none ] || exit 98
    case "$2" in
      of=*/prior-boot.??????|of=*/prior-init.??????)
        dst=${2#of=}
        case "$1" in
          if=/dev/block/b) which=boot ;;
          if=/dev/block/i) which=init ;;
          *) exit 97 ;;
        esac
        [ "$dst" = "$(cat "/model-only/$which")" ] || exit 97
        [ -f "$dst" ] && [ ! -L "$dst" ] && [ ! -s "$dst" ] || exit 97
        echo "$which" >> /model-only/backups
        case "$CASE:$which" in
          full:boot|full_init:init) exit 96 ;;
          missing_file:boot) /usr/bin/rm -- "$dst" || exit 96 ;;
          short_backup:boot) exec /model-tools/dd "$@" count=1 ;;
        esac
        /model-tools/dd "$@" || exit 96
        case "$CASE:$which" in
          bad_backup:boot)
            printf '?' | /model-tools/dd of="$dst" bs=1 conv=nocreat,notrunc,fsync status=none || exit 96 ;;
          inode:boot) swap_inode "$dst" ;;
          swap_after_first:init|swap_before_check:init)
            swap_inode "$(cat /model-only/boot)" ;;
        esac ;;
      of=/dev/block/i|of=/dev/block/b)
        label=${2##*/}
        [ ! -e /data/adb/ksu/dodge-354-r410.allow ] && [ -f consumed ] || exit 99
        case "$1" in
          if=*/prior-*) label="r$label" ;;
        esac
        echo "$label" >> /model-only/log
        case "$CASE:$label" in
          refuse:i|both:rb) exit 72 ;;
          partial_init:i|partial_boot:b|both:b|repair_swap:b)
            /model-tools/dd "$@" count=1 || exit 74
            if [ "$CASE" = repair_swap ]; then swap_inode "$(cat /model-only/boot)"; fi
            exit 73 ;;
          short_ok:b) exec /model-tools/dd "$@" count=1 ;;
          broken_init:b)
            /model-tools/dd "$@" && printf '?' | /model-tools/dd of=/dev/block/i bs=1 conv=nocreat,notrunc,fsync status=none
            exit $? ;;
        esac
        exec /model-tools/dd "$@" ;;
      *) exit 97 ;;
    esac ;;
  *) exit 100 ;;
esac
