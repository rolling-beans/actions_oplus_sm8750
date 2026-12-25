"""Emit a read-only Android probe. Never executes it or reads an installer as code."""
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
R410 = HERE.parent / "r410"


def render():
    raw = (R410 / "read410.sh").read_bytes()
    if sha256(raw).hexdigest() != "1a97d9f267f0644f4e04df2b4a08e46c22bc6e8662545aaff18d2bfbf476e1c6":
        raise ValueError("unexpected baseline")
    check = raw.decode("ascii")
    # Keep the original ROM, HAL, OTA, manager, ZIP, free space and absence
    # checks, but remove the requirement for old partition contents.
    pre = check[check.index("stop49()"):check.index("# Read the public binding")]
    tail = check[check.index("# Conservative headroom"):].split("printf '%s\\n' 'R410 READ_OK", 1)[0]
    if "state49" not in tail or "READ_OK" in tail:
        raise ValueError("context boundary")
    return HEADER + OBSERVE + pre + tail + FINISH


HEADER = """#!/system/bin/sh
# R4.12. Record both targets even on errors. Never output the private LKM hash.
PATH=/system/bin
export PATH
set -f
[ "$#" = 0 ] && [ "$(id -u)" = 0 ] || exit 2
"""
OBSERVE = r"""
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
      boot_b:03c58ef0f454f864abaed616e3d05b39c442d386193590490c5fc6f404ebb749) echo TEST354 ;;
      init_boot_b:8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07) echo CLEAN37 ;;
      init_boot_b:*)
        tag=$(printf 'dodge-r410:%s' "$sum" | sha256sum) || return 1
        if [ "${tag%% *}" = 8afb9e4e1c371851cb5ab19b0a0625aff03ae18e722d2bf2b6044d563e8ac033 ]; then
            echo KNOWN_LKM
        else
            echo UNKNOWN
        fi ;;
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
"""
FINISH = r"""
[ "$(getprop ro.crdroid.build.version)" = 13.2 ] || stop49 ROM_VERSION
) || { echo 'R412 CONTEXT_UNVERIFIED'; exit 2; }
[ "$extras" = yes ] || { echo 'R412 NON_TARGET_CHANGED_OR_UNREADABLE'; exit 2; }
case "$b:$i" in
    TEST354:CLEAN37) echo 'R412 TARGET_BYTES | verify log and boot session separately'; exit 0 ;;
    STOCK37:KNOWN_LKM) echo 'R412 BASELINE_BYTES'; exit 10 ;;
    STOCK37:CLEAN37) echo 'R412 STOCK_WITHOUT_LKM'; exit 11 ;;
    *) echo 'R412 UNSAFE_OR_UNVERIFIED'; exit 2 ;;
esac
"""


if __name__ == "__main__":
    print(render(), end="")
