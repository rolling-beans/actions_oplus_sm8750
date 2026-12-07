#!/system/bin/sh
MODDIR=${0%/*}
# Late KernelSU activation cannot capture evidence that has already vanished.
/system/bin/sh "$MODDIR/collect.sh" early late-load >/dev/null 2>&1 &
exit 0
