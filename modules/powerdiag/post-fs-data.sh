#!/system/bin/sh
MODDIR=${0%/*}
PD_DATA=/data/adb/powerdiag PD_RUN=/dev/powerdiag PD_PROC=/proc PD_SYS=/sys PD_BB=
. "$MODDIR/lib.sh"
pd_find_busybox || exit 0
# Keep the synchronous boot hook small: pstore is the first bulk source copied.
bb timeout -s TERM -k 1 5 /system/bin/sh "$MODDIR/collect.sh" early >/dev/null 2>&1
exit 0
