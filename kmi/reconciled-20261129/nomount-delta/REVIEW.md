# NoMount revision delta and historical reboot failure

Date: 2026-11-29. Read-only GitHub/source/log review. No phone changes or remote writes.

## Main finding: the diagnostic CI used an older release

The diagnostic source revision `dcd77d03e9912f397a586d7da81694d1628f170e`
is an ancestor of the previously observed `87b05967532a039f5d3bea660eadcabed43d3e71`,
**11 commits behind**. It is the November 19 version-bump commit for v2.3.1.
The currently observed upstream `dev` ref remains `87b0596`.

The reason is established from the workflow, setup script, and log. The inherited
ICC/remaining workflow downloads `kernel/setup.sh` from `dev`, then executes it as
`bash -` with no revision argument. The pinned
[`setup.sh`](https://github.com/maxsteeel/nomount/blob/87b05967532a039f5d3bea660eadcabed43d3e71/kernel/setup.sh)
selects the newest `v*` tag when it receives no argument. The ICC run log explicitly
reports checkout of `v2.3.1`. Downloading the installer from `dev` does not select
the `dev` source revision.

The newer VPNHide research workflow already passes `dev` explicitly using
`bash -s -- dev`. Therefore this is a difference between inherited research
workflows, not evidence of an upstream dev rollback. The object-only diagnostics
did not install this older source on the phone.

## Relevant changes between the two revisions

The [reverse comparison](https://github.com/maxsteeel/nomount/compare/dcd77d03e9912f397a586d7da81694d1628f170e...87b05967532a039f5d3bea660eadcabed43d3e71)
contains a known shutdown fix:
[`c803cbf0`](https://github.com/maxsteeel/nomount/commit/c803cbf0ad2c2dce695cece50259c16d0a84361c),
which retains native whiteout parents as a full `struct path` instead of only
holding a dentry. This also pins the mount, and releases it synchronously when
the corresponding child view is emptied. It prevents a filesystem's final
teardown from racing ahead of the existing rule-drain mechanism.

This fix is **present in 87b0596 and absent in dcd77d0**. It is not a newly found
fix beyond the source associated with the previously observed NoMount installation.

The motivating [issue #132](https://github.com/maxsteeel/nomount/issues/132)
describes shutdown panic with whiteouts under `/storage/emulated/0/...`, Android 17,
kernel 6.1.157 WildKernel. Its reproducer involves emulated storage/FUSE, whereas
the VPNHide feature creates whiteouts for network-interface paths under `/proc`
and `/sys`. The user's clarification that the old failure occurred during a
reboot makes shutdown teardown a relevant phase to consider, but does not establish
the same cause. No matching panic trace or exact historical NoMount revision has
been produced. A reboot also includes a subsequent startup phase.

Other potentially related changes already present in 87b0596 are:

- `5f33211e`: backing-directory lookups go through the VFS unlocked lookup helper,
  with proxy inodes on the virtual superblock. This corrects parent-locking and
  superblock-identity violations. It does not establish a fix for the historical
  VPNHide `/proc`/`/sys` reboot event.
- `0efde363`: stronger locking around userspace bootloop detection and module
  disabling.
- `6b28a193`: a stable `/proc/stat` boot-time fallback for identifying a boot,
  replacing a changing wall-clock value. This concerns detection bookkeeping,
  not proof of a kernel crash cause.

## Conclusion

No new upstream fix for the user's historical event was established. The useful
new result is a concrete provenance difference: the inherited diagnostic workflow
selects the release tag, which lacks the known shutdown fix already included in
87b0596. Record the resolved NoMount revision explicitly when preparing any future
full build; do not carry this older selection forward inadvertently while merging
research branches.

The user's report remains **one historical bootloop during reboot, with no new
NoMount experiment**. This review does not change that observation or claim to have
identified its cause. Machine-readable commit ancestry and the complete eleven-
commit list are in `delta.json`.
