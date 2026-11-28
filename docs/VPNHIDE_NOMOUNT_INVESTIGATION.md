# VPNHide Next / NoMount bootloop investigation

Date: 2026-11-29. Status: **the historical bootloop cause is not established**.

This investigation combines pinned source review and read-only inspection of
the currently running OnePlus 13. It does not reproduce the failing option on
the phone. No settings, rules, services, modules or partitions were changed.

## Observed current device state

| Item | Observation |
|---|---|
| Android / kernel | Android 17, `6.6.144-palaziks-ShiftPorts` |
| VPNHide app and built-in module | 2.5.9 |
| NoMount module | `v2.3.1 (796-87b0596-dev)` |
| Live NoMount kernel API | `nm version` returns `23 (796)` |
| `useNoMountForFileHiding` | `false` |
| `kernelHookMask` | `4294967295` |
| NoMount rules | 14 redirects / virtual directories; zero whiteouts |
| NoMount UID exclusions | Empty |
| Boot completion | `sys.boot_completed=1` |
| Current boot reason | `reboot,` |
| pstore | No records |
| VPNHide daemon log | Empty |

The live driver build number agrees with the installed module. This is not
binary attestation that every compiled source byte matches the reported
NoMount revision. It also does not establish the versions in the historical
failed boot.

The configuration initially appeared absent from the SSH process's Android
app mount namespace. Read-only comparison of mount namespace IDs and the
daemon's process-root view confirmed that the daemon and PID 1 see the
existing configuration. Its absence from the SSH namespace is not evidence
of a damaged VPNHide configuration.

Available KernelSU saved logs cover the recent November 28/29 boots. The
previous log records successful NoMount initialization and boot completion;
the inspected logs do not establish the reported failed boot. DropBox's
available system-entry index from November 27 onward contains SYSTEM_BOOT
entries, with no system_server watchdog/crash entry matching this event.
The inspected vendor ramdump/ssrdump directories contain no files. Early
PMIC probe warnings occur before VPNHide's daemon stage and are not evidence
of a NoMount-triggered bootloop. Absence of a saved crash record does not
exclude an earlier panic or hang.

Raw application selections, full device logs and unrelated module names are
not included in this public report. Aggregate observations are in
`kmi/vpnhide-20261129/nomount-readonly-summary.json`.

## Source anchors

- VPNHide backend used by the completed KMI experiment:
  [`1d68113b8cf48b0f9252332921c3245bcb75ca8c`](https://github.com/soranerai/vpnhide_next_backend/tree/1d68113b8cf48b0f9252332921c3245bcb75ca8c).
- Inspected backend main:
  [`bc55448046fd120c25ab110697deccec74681eaa`](https://github.com/soranerai/vpnhide_next_backend/tree/bc55448046fd120c25ab110697deccec74681eaa).
  `daemon/file_hiding.c`, `daemon/main.c` and `daemon/network.c` have identical
  blob SHAs at these two revisions.
- Historical backend v2.5.5:
  [`82abd57857f7afe3ef0f7c0f7ec8fa3a9ed76c45`](https://github.com/soranerai/vpnhide_next_backend/tree/82abd57857f7afe3ef0f7c0f7ec8fa3a9ed76c45).
- NoMount revision reported by the installed module:
  [`87b05967532a039f5d3bea660eadcabed43d3e71`](https://github.com/maxsteeel/nomount/tree/87b05967532a039f5d3bea660eadcabed43d3e71).
  This is also the inspected `dev` head. `master@6849f00...` is ten commits
  behind it, so switching to master would not be an update.

## The setting's execution path

The frontend writes `globalConfig.useNoMountForFileHiding` into the
Device Protected Storage JSON configuration and invokes `vpnhide-ctl load`.
The daemon independently reads the same setting when updating interfaces.
For the built-in module, `post-fs-data.sh` checks driver status; `service.sh`
starts the daemon after waiting for the application in PackageManager.

When the NoMount setting is enabled, the daemon calls
`file_hiding_sync_interfaces()` and executes the following command separately
for each of six paths per detected VPN interface:

```text
/data/adb/modules/nomount/bin/nm rule add --whiteout PATH
```

| Per-interface path |
|---|
| `/sys/class/net/<ifname>` |
| `/proc/sys/net/ipv4/conf/<ifname>` |
| `/proc/sys/net/ipv6/conf/<ifname>` |
| `/proc/sys/net/ipv4/neigh/<ifname>` |
| `/proc/sys/net/ipv6/neigh/<ifname>` |
| `/proc/net/dev_snmp6/<ifname>` |

The code uses `fork()` / `execl()` with separate arguments, not a shell.
Updates happen at daemon startup, interface events/followups and periodic
10-second scans. These paths are per-interface entries; they are not whole
`/proc/net/dev` or routing tables.

Sources: [frontend setter](https://github.com/soranerai/vpnhide_next/blob/e20f93eeca5f21ff9713f3ae7071574d06e51f36/lsposed/app/src/main/kotlin/dev/soranerai/vpnhidenext/FileHidingSettingsPrefs.kt),
[daemon file hiding](https://github.com/soranerai/vpnhide_next_backend/blob/1d68113b8cf48b0f9252332921c3245bcb75ca8c/daemon/file_hiding.c),
[built-in service](https://github.com/soranerai/vpnhide_next_backend/blob/1d68113b8cf48b0f9252332921c3245bcb75ca8c/kpatch/module/service.sh).

## Findings established by source inspection

### 1. The whiteouts are global

VPNHide does not pass `--uid` or `--uid-range`, and its NoMount path function
does not receive the selected app UIDs. In the inspected NoMount,
`target_uid=uid_end=0` means a default rule for every fsuid, not a root-only
rule. UID 0 and 1000 have no automatic exclusion. Explicit NoMount UID
exclusions and isolated-UID handling are separate mechanisms.

Thus the selected-app policy is not the scope of these filesystem whiteouts.
They can affect privileged consumers of the same network paths. Whether
that actually caused a critical service failure on this device remains
unproven.

Sources: [NoMount CLI](https://github.com/maxsteeel/nomount/blob/87b05967532a039f5d3bea660eadcabed43d3e71/userspace/src/nm.h),
[NoMount rule selection and VFS handling](https://github.com/maxsteeel/nomount/blob/87b05967532a039f5d3bea660eadcabed43d3e71/kernel/src/nomount.c).

### 2. Current integration has incomplete lifecycle/error handling

At the inspected 2.5.9/current backend source:

- Turning the setting off does not delete already added NoMount rules.
- Disappearing interfaces do not cause removal of their rules.
- Return values from the six rule-add operations are ignored; partial
  failure is not reported or rolled back by the caller.
- Tool detection checks only that the `nm` executable exists and is
  executable. It does not check module disable/remove markers, NoMount
  safe mode, or kernel API compatibility.
- `kernelHookMask` bit 18 gates SUSFS handling; it does not prevent the
  explicitly selected NoMount branch. This is observed semantics, not
  automatically a UI-contract violation.
- The nominal two-second subprocess timeout ends with SIGKILL followed by
  blocking `waitpid()`. It does not bound a child stuck in uninterruptible
  kernel sleep.

Rules are in-memory kernel objects. They remain after daemon exit until
removed, but do not survive a reboot as the same objects. The retained
VPNHide setting causes them to be added again after boot.

These are relevant source findings. None alone proves the historical
bootloop.

### 3. Re-adding a path is not a guaranteed refresh of a procfs binding

NoMount's first insertion constructs topology and hooks a parent inode.
Replacing an already registered path publishes a new rule array without
repeating that topology construction. A dynamic procfs parent can be
recreated or differ between namespaces while the logical path stays the
same. Repeating `rule add` therefore does not establish that every new
parent inode has the necessary hooks.

The reviewed whiteout path has no backing target and materializes a negative
dentry directly. No simple redirect-to-self recursion was found. The
reviewed lookup/eviction chain also did not establish recursive acquisition
of the rule mutex. These exclusions are limited source observations, not
a proof that all races or lifetime problems are absent.

## Historical 2.5.5 must be treated separately

The older daemon lived in
[`kmod/vpnhide_daemon.c`](https://github.com/soranerai/vpnhide_next_backend/blob/82abd57857f7afe3ef0f7c0f7ec8fa3a9ed76c45/kmod/vpnhide_daemon.c).
It included a registration/generation cache, stale-path pruning and cleanup
when the NoMount setting was turned off. Later changes removed those
mechanisms:

- [`395766310...`](https://github.com/soranerai/vpnhide_next_backend/commit/395766310d1d252a7ee06030a327defee396ce98): generation/stale pruning.
- [`8a937e6ff...`](https://github.com/soranerai/vpnhide_next_backend/commit/8a937e6ff9cfd6dba19ce09c459dff2cbd344861): registration cache and off-toggle cleanup.

Consequently, the current absence of cleanup cannot be attributed to a
bootloop that happened specifically on 2.5.5. The version and failure phase
of the user's event still need confirmation.

## Related upstream reports

[NoMount issue #62](https://github.com/maxsteeel/nomount/issues/62) was opened
by the VPNHide author for the same six per-interface paths. It reports
inconsistent whiteout behavior after interface recreation. The maintainer's
[November 13 reply](https://github.com/maxsteeel/nomount/issues/62#issuecomment-6858603980)
acknowledges remaining pseudo-filesystem limitations and says the current
VPNHide integration was not tested. Closure of this issue is not evidence
that the behavior was fixed. The issue concerns hiding consistency, not a
proven bootloop.

[NoMount issue #132](https://github.com/maxsteeel/nomount/issues/132) describes
a shutdown panic for whiteouts under `/storage/emulated/0`. Its native-parent
path-pinning fix,
[`c803cbf0...`](https://github.com/maxsteeel/nomount/commit/c803cbf0ad2c2dce695cece50259c16d0a84361c),
is already included in installed `87b0596`. Different paths and failure phase
mean that report is not an established explanation for this case.

## Next evidence needed

First establish the failed version combination and whether failure happened
immediately after the toggle, after VPN-interface creation/recreation, or
only on a subsequent boot. That determines which daemon implementation and
which phase to reproduce.

A contained kernel/QEMU reproduction can then separate each path and each
phase (add, lookup, interface recreation, delete) using the matching NoMount
source. A successful synthetic test would not establish Android service
compatibility; a concrete failure trace could identify a kernel mechanism.
This VM experiment has not yet been run.

On-device re-enabling, rule changes, persistent logging changes and reboots
require a separate explicit decision. None was performed here. The KMI
header PR addresses build-time exported-symbol versions and should not
claim to fix this runtime NoMount issue.
