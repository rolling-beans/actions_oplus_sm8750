# R2-ZSTD: fresh active-firmware binary-consumer audit

Date: 2026-12-03. Compared the exact linked Image export tables of CI run 47107506419 (control and ZSTD 1.6.0 candidate), following the causal analysis in the parent directory. Read-only device access through the user's authorized Tailscale SSH. No flashing, module insertion, reboot, device write, or persistent configuration change.

## Scope and capture

- Same boot ID, active slot, and kernel release before/after capture.
- Scan regular .ko / .ko.gz / .ko.xz / .ko.zst files under standard vendor, vendor_dlkm, system_dlkm, odm, odm_dlkm, system, system_ext and product filesystems (not arbitrary user data). 498 vendor_dlkm and 95 system_dlkm binaries; vendor/lib/modules is an alias for vendor_dlkm/lib/modules.
- Stream both module directories and load metadata to the VPS; the archive's exact file inventory matches the initial filesystem enumeration. No nonregular module entries.
- Read only the 4 KiB headers of active boot, init_boot and vendor_boot. Boot v4 has no ramdisk. Active vendor_boot v4 has one platform ramdisk fragment. Read bounded ramdisk ranges and vendor ramdisk table, not full unrelated partitions. Active init_boot contains no modules.
- Legacy LZ4 blocks decoded with liblz4, newc CPIO checked and streamed to a private disk workspace. Vendor ramdisk has 399 regular module files, one archive, no other nonregular module members. Independently SHA-256 each ramdisk file and its normal-file counterpart: all 399 match by name and full binary content. Thus 992 source occurrences but 593 unique binaries.
- All 570 loaded module names are present among these files. This is name coverage, not an attestation of the in-memory bytes of each loaded module. No arbitrary future/external modules or inactive slot examined.

The private snapshots and detailed per-module manifest remain on the authorized VPS. Do not publish firmware bytes, fingerprints, module paths or hashes. Only aggregate results, public CI identifiers/hashes and reproducible analysis scripts are in this repository.

## Results

| Set | Modules | Required CRC records | Baseline mismatches | Candidate mismatches |
| --- | ---: | ---: | ---: | ---: |
| All distinct normal-file binaries | 593 | 34,360 | 0 | 0 |
| All vendor_boot module files | 399 | 19,142 | 0 | 0 |
| Normal first-stage load list and resolved closure | 125 | 5,439 | 0 | 0 |
| Currently loaded names | 570 | 31,812 | 0 | 0 |

All 593 unique binaries were parsed as little-endian AArch64 ET_REL, with no incomplete captures. Required and provided CRCs independently match kmod 34.2 output. The 313 valid modules with no exports produce ENODATA in kmod --show-exports; an empty set is accepted only when the independent ELF collector also reports no exports and no uncertainty. All 33,767 undefined GLOBAL/WEAK references have corresponding version records (each module also has one extra module_layout record). No direct imports or undefined references to any of the 48 ZSTD wrapper exports, including all 13 changed CRCs; no ZSTD/FSE/HUF-prefix references. All source copies of vendor_boot share the audited byte content. The normal first-stage load list contains 123 module names; resolving transitive module-provided CRC dependencies within the 399 ramdisk modules adds two, with zero unresolved dependencies. Recovery list contains all 399, and all their CRCs resolve within vmlinux + the ramdisk providers. This checks availability and CRCs, not the kernel's exact init ordering or runtime initialization behavior.

The historical record of 34,353 import entries is not reused as a count for the current capture: the new measurement is 34,360. We have not assigned the reason for the difference to particular firmware changes.

## Reproduction

The two scripts here operate on local read-only snapshots, not the phone itself. Use a disk-backed private directory, not /tmp (tmpfs). The original capture names are:
- module-roots.tar: stdout of tar -C / -cf - vendor_dlkm/lib/modules system_dlkm/lib/modules over authorized SSH.
- roots.txt: filesystem listing grouped with ROOT /path records.
- boot_a.header, init_boot_a.header, vendor_boot_a.header: first 4096 bytes of active slot, read using dd if= with no phone-side output file.
- vendor-ramdisk.bin, vendor-table.bin, init-ramdisk.bin: exact unpadded regions derived from header. For this capture, offsets/sizes (bytes) respectively 4096/17270862, 23752704/108, 4096/2756817. Each was read in whole 4096-byte blocks then truncated to the exact declared size on the VPS only.
- boot-and-loaded.txt: boot ID, slot suffix, /proc/modules output.

Run extract_module_sources_streaming.py <snapshot-directory>. It checks and extracts only module and load metadata into sources/. Compare its inventory to roots.txt; verify module entries are regular. Build file-hashes-private.json as a mapping from source label (vendor_dlkm, system_dlkm, vendor_boot) to arrays [path relative to sources/<label>, module name normalized '-' to '_', SHA-256]. The previous ELF collector is scripts/kmi_collect_android.py at 11e6d18501ba8159e35038689f06bcc9beacd9be; copy that exact file alongside the audit script (hash in public report). Then run audit_live_modules.py <snapshot-directory> <CI-evidence-directory>, with control/ and candidate/ extracted archives from run 47107506419. Verify the archive digests recorded in the parent summary. Compare providers separately for normal roots and first-stage module set; do not assume modules from normal filesystems are accessible during early boot. The scripts intentionally assert the counts and conditions of this particular capture and fail closed for drift.

## Disposition

Fresh observed module-import compatibility: PASS (scope above). Real private type layout and memory-contract deltas remain established. A caller using a fixed old workspace size or assuming an old private layout would not be covered merely by CRC equality; no such direct binary consumer was found in the captured firmware. Cross-version host tests already passed, but ARM64 runtime, indirect crypto consumers, startup/teardown behavior, and actual boot are not proven by this audit.

The original strict CI gate is still unchanged and the ZSTD candidate is not yet admitted for flashing. A future narrow version-specific review gate can require the exact measured 13 old/new CRC pairs and two BTF layout deltas, exact source and firmware evidence, zero unrelated changes and zero consumer mismatch. Do not globally disable MODVERSIONS, forge CRCs, or replace the strict gate with a blanket exclusion for ZSTD. Any release/boot decision is separate.
