#!/system/bin/sh
# The manager action is read-only. Export/archive/removal are deliberate tasks.
MODDIR=${0%/*}
PD_BB=
. "$MODDIR/lib.sh"
pd_find_busybox || exit 1
printf 'Power Diagnostics R1\nLogs: /data/adb/powerdiag/boots\n'
if [ -f /data/adb/powerdiag/CAPTURE_FULL ]; then
  bb cat /data/adb/powerdiag/CAPTURE_FULL
fi
for pd_dir in /data/adb/powerdiag/boots/*; do
  [ -d "$pd_dir" ] && [ ! -L "$pd_dir" ] || continue
  printf '\nBoot: %s\n' "${pd_dir##*/}"
  [ ! -f "$pd_dir/status.txt" ] || bb tail -n 8 "$pd_dir/status.txt"
  [ ! -f "$pd_dir/events/recorder-status.txt" ] || bb tail -n 8 "$pd_dir/events/recorder-status.txt"
done
