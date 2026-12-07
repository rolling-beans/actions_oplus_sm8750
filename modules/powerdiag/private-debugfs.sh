#!/system/bin/sh
# Must only be invoked by collect.sh under a newly created mount namespace.
MODDIR=${0%/*}
PD_BB=
. "$MODDIR/lib.sh"
pd_find_busybox || exit 1
# Defense in depth: refuse direct invocation in PID 1's mount namespace.
pd_self=$(bb readlink /proc/self/ns/mnt)
pd_init_ns=$(bb readlink /proc/1/ns/mnt)
pd_parent_ns=$1
case "$pd_parent_ns" in 'mnt:['*']') ;; *) exit 1 ;; esac
[ -n "$pd_self" ] && [ -n "$pd_init_ns" ] && [ "$pd_self" != "$pd_init_ns" ] && [ "$pd_self" != "$pd_parent_ns" ] || {
  printf 'debugfs_unavailable: no independent mount namespace\n'; exit 1;
}
bb mount --make-rprivate / || exit 1
# No propagation relationship may remain before mounting anything.
bb awk '/ shared:| master:/ { bad=1 } END { exit bad ? 1 : 0 }' /proc/self/mountinfo || exit 1
/system/bin/mount -t debugfs -o ro,nosuid,nodev,noexec debugfs /sys/kernel/debug || exit 1
printf 'PON entry timestamps refer to current-boot parsing; the ring has no incident wall clock.\n'
printf 'IPC reads may advance a shared read cursor; an empty log can mean it was read earlier.\n'
for pd_file in /sys/kernel/debug/ipc_logging/pmic_pon/log /sys/kernel/debug/suspend_stats /sys/kernel/debug/sleep_time /sys/kernel/debug/qcom_stats; do
  printf '\n[%s]\n' "$pd_file"
  if [ -f "$pd_file" ] && [ -r "$pd_file" ]; then
    bb head -c 65536 "$pd_file"
  else
    printf 'unavailable_or_directory\n'
  fi
done
# Exiting this private namespace drops the mount. No global unmount is needed.
