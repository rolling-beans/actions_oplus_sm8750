#!/system/bin/sh
MODDIR=${0%/*}
PD_DATA=/data/adb/powerdiag PD_RUN=/dev/powerdiag PD_PROC=/proc PD_SYS=/sys PD_BB=
. "$MODDIR/lib.sh"
pd_find_busybox || exit 0
/system/bin/sh "$MODDIR/collect.sh" service >/dev/null 2>&1 &
# Magisk lacks the KernelSU boot-completed hook. This one-shot fallback has no
# wake alarm and records its actual stage/time/property even if boot is slow.
(
  bb sleep 60
  /system/bin/sh "$MODDIR/collect.sh" late service-delayed-60s
) >/dev/null 2>&1 &
exit 0
