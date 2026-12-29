#!/bin/sh
# R4.18 bubblewrap-only adapters. /model-tools holds actual Linux AOSP applets.
# All sources and destinations below are ordinary files in a synthetic namespace.
[ -f /model-only/isolated ] && [ -f /dev/block/b ] && [ -f /dev/block/i ] || exit 90
[ -f /model-tools/stat ] && [ -f /model-tools/dd ] && [ -f /model-tools/mktemp ] || exit 91
swap_inode() {
    # Preserve the bytes and metadata, but ensure the old inode remains allocated.
    /usr/bin/cp -p -- "$1" ./duplicate &&
        /usr/bin/mv -- ./duplicate "$1" || exit 92
}
case ${0##*/} in
  pm)
    case "$*" in
      "list packages --show-versioncode com.resukisu.resukisu")
        code=35354
        [ "$CASE" != pm_error ] || exit 91
        if [ "$CASE" = wrong_version ] || { [ "$CASE" = late_manager_change ] && [ -f /model-only/boot ]; }; then
            code=35351
        fi
        echo "package:com.resukisu.resukisu versionCode:$code" ;;
      "path com.resukisu.resukisu")
        echo package:/data/app/fixture/base.apk
        if [ "$CASE" = pm_multi ]; then echo package:/data/app/fixture/extra.apk; fi ;;
      *) exit 91 ;;
    esac ;;
  uname) if [ "$CASE" = stock ]; then echo 6.6.164-4k-g8dc24ab4282d; else echo 6.6.164-palaziks-ShiftPorts; fi ;;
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
      %s:/data/app/fixture/base.apk) echo 11227592 ;;
      %s:/data/app/fixture/lib/arm64/libksud.so) echo 6085435 ;;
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
        case "$CASE" in
          daemon) echo changed ;;
          old_daemon) echo 19945274734af308897f1872f634bb49dc0caf42c450c4b9ec838cad4ce7cb06 ;;
          *) echo 7535cd850f46aac2be6fa42323019077c463261244520488a19cdb4636d067b8 ;;
        esac ;;
      /data/app/fixture/base.apk)
        if [ "$CASE" = apk_modified ]; then echo changed; else echo 738d8625a65ae5a907423805382615082015b0f361b368804944da1fdb2d0fe0; fi ;;
      /data/app/fixture/lib/arm64/libksud.so)
        if [ "$CASE" = native_modified ]; then echo changed; else echo 7535cd850f46aac2be6fa42323019077c463261244520488a19cdb4636d067b8; fi ;;
      /sys/kernel/notes)
        if [ "$CASE" = wrong_notes ]; then echo changed; else echo 5270a36ed3090572bc1b6eaf439eb35a521b8f22e777c0acdb97857a50358cde; fi ;;
      /sys/kernel/btf/vmlinux)
        if [ "$CASE" = wrong_btf ]; then echo changed; else echo f1806356aae5fb78a37e29ff4d3d24f128e28bd45ac56a9ebd8e9a0398380a98; fi ;;
      /dev/block/i)
        case "$CASE" in
          late_init) [ ! -f /model-only/boot ] || { echo changed; exit; } ;;
          consumed_init) [ ! -f consumed ] || { echo changed; exit; } ;;
          broken_init) [ ! -f /model-only/log ] || { echo changed; exit; } ;;
        esac ;;
      /dev/block/b)
        [ "$CASE" != late_boot ] || [ ! -f /model-only/boot ] || { echo changed; exit; } ;;
    esac
    case "$1" in /data/adb/ksud|/data/app/fixture/*|/sys/kernel/*|/dev/block/by-name/*) exit 0 ;; esac
    exec /usr/bin/openssl dgst -sha256 -r "$1" ;;
  mktemp)
    [ "$#" = 1 ] || exit 96
    case "$1" in
      "$PWD/prior-boot.XXXXXX") which=boot ;;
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
    esac
    printf '%s\n' "$path" ;;
  dd)
    printf '%s\n' "$2" >> /model-only/dd-destinations
    [ "$#" = 5 ] && [ "$3" = bs=1048576 ] &&
        [ "$4" = conv=nocreat,notrunc,fsync ] && [ "$5" = status=none ] || exit 98
    case "$2" in
      of=*/prior-boot.??????)
        dst=${2#of=}
        case "$1" in
          if=/dev/block/b) which=boot ;;
          *) exit 97 ;;
        esac
        [ "$dst" = "$(cat "/model-only/$which")" ] || exit 97
        [ -f "$dst" ] && [ ! -L "$dst" ] && [ ! -s "$dst" ] || exit 97
        echo "$which" >> /model-only/backups
        case "$CASE:$which" in
          full:boot) exit 96 ;;
          missing_file:boot) /usr/bin/rm -- "$dst" || exit 96 ;;
          short_backup:boot) exec /model-tools/dd "$@" count=1 ;;
        esac
        /model-tools/dd "$@" || exit 96
        case "$CASE:$which" in
          bad_backup:boot)
            printf '?' | /model-tools/dd of="$dst" bs=1 conv=nocreat,notrunc,fsync status=none || exit 96 ;;
          inode:boot) swap_inode "$dst" ;;
        esac ;;
      of=/dev/block/b)
        label=${2##*/}
        [ ! -e /data/adb/ksu/dodge-356-r418.allow ] && [ -f consumed ] || exit 99
        case "$1" in
          if=*/prior-*) label="r$label" ;;
        esac
        echo "$label" >> /model-only/log
        case "$CASE:$label" in
          refuse:b|both:rb) exit 72 ;;
          partial_boot:b|both:b|repair_swap:b)
            /model-tools/dd "$@" count=1 || exit 74
            if [ "$CASE" = repair_swap ]; then swap_inode "$(cat /model-only/boot)"; fi
            exit 73 ;;
          short_ok:b) exec /model-tools/dd "$@" count=1 ;;
        esac
        exec /model-tools/dd "$@" ;;
      *) exit 97 ;;
    esac ;;
  *) exit 100 ;;
esac
