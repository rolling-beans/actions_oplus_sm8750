#!/system/bin/sh
MODDIR=${0%/*}
/system/bin/sh "$MODDIR/collect.sh" late boot-completed-hook >/dev/null 2>&1 &
exit 0
