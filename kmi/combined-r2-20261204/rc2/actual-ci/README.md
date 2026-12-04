# Actual RC2 package and pre-flash read-only evidence

Run 47328871879 at 7e6c6b7d passed both jobs (28m41s).
All four artifact ZIP hashes checked, complete 38-predicate gate replayed
independently, exact approved Image and all 12 installer files/modes
verified in the final archive. RC1 and RC2 linked export tables and
build .config are byte-identical; only the VPNHide UAPI version header
changes in the recorded source manifest. Artifact 15840900540 contains
the installation ZIP and manifest, with expiry 2027-01-03.

All 34,360 imports in the retained firmware module audit resolve
against actual RC2 linked exports. On 2026-12-04 the mounted module
inventory was rechecked read-only: all 593 module paths and hashes
match the December 3 snapshot, same boot ID and same 570 loaded names.
The previously captured 399 vendor_boot copies are not rescanned.
No slot check, partition read, recovery check, backup, or device write
was performed, at the owner's request.

The running kernel's /proc/config.gz is byte-identical to IKCONFIG
extracted from the historical master package. RC2's embedded config
differs from it only in the four compiler identity fields. Both
historical and RC2 embedded configurations display CONFIG_IP6_NF_NAT=n
while their build .config has y. Cause: the pinned IPv6_NAT_FIX.patch
at palazik/kernel_patches 060d753e modifies kernel/config_data before
compression, not KCONFIG_CONFIG. RC2's actual kbuild log confirms the
transformation. This is a pre-existing intentional reporting difference,
not a new RC2 configuration regression.

Baseline: Android API 37, SELinux Enforcing, 12 core Binder services
present, VPNHide backend 30001, F2FS /data, no swap in use, zram0
disksize zero, 570 modules loaded. Kernel ring buffer pattern counts
show no fatal, unknown-symbol, version-mismatch, OOM or hung-task
patterns; regulator alarms were already present. These counts cover
the retained ring buffer, not the complete boot history. CPU policy
and memory values are a point-in-time baseline, not a benchmark.
Full private captures remain on authorized VPS; no device identifiers
or module file hashes are published here. Actual boot and runtime
testing are still pending. No flashing authorization.
