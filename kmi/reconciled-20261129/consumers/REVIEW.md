# ICC consumer compatibility reconciliation

Date: 2026-11-29. Read-only analysis; no phone, repository, module, or kernel changes.

## Decision

The ICC experiment establishes the origin of the CRC differences, but its variant
is unsuitable for integration into this device's current kernel/module combination.
All 72 captured imports of the affected ICC symbols expect the unmodified CRCs.
Changing to the experimental CRCs would introduce version mismatches for 27 modules,
including 18 marked as requested during boot. No captured consumer expects the
experimental CRC for an affected symbol.

The proposed integration after successful STG restoration in the parallel conversation
must therefore be revised. Keep the normal compiler attribute and the current CRCs;
retain the experimental `__GENKSYMS__` adjustment only as a causal probe.

## Counterfactual audit

Inputs:

- Measured object experiment: [run 46272036894](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46272036894),
  build commit `6ac467e8305986c407cf5b9fbe9e70fb72101bcb`.
- Its original report SHA256:
  `12ab2f61c68a338501f0099ca7410c72fe5d016b4cbbc5e26e8e8e4a0223c4d1`.
- Independently linked current VPNHide candidate: [run 46201481825](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825),
  symvers SHA256 `3d6e95d80de6611bd319a421425a04c78f4ae3f1b2c224401d4f8f8c9f2a3fe3`.
- The existing collection of 593 modules: 498 vendor and 95 system_dlkm modules,
  with 34,353 required symbol-version entries. No manifest paths, firmware
  fingerprints, or private module metadata are included in the public result.

Method: verify that every original CRC in the nine measured object deltas matches
the full linked candidate; overlay those nine variant CRCs in memory, leaving every
other kernel export untouched; run the existing module-import comparison against
both dictionaries, resolving module-provided imports against the complete collection.
No synthetic kernel image or on-device loading test was produced.

| Audit result | Current linked candidate | Nine-CRC overlay |
|---|---:|---:|
| Matched required imports | 34,353 | 34,281 |
| CRC mismatch instances | 0 | 72 |
| Modules with a mismatching import | 0 | 27 |
| Such modules marked boot requested | 0 | 18 |
| Added or removed exports | 0 | 0 |

The machine-readable result is `counterfactual-module-imports.json`.

## All nine measured deltas and their consumers

Every captured importer in the table requires the **control CRC**.

| Export | Control CRC | Experimental CRC | Importing modules | Boot-requested importers |
|---|---|---|---:|---:|
| `devm_of_icc_get` | `0xd9261ec1` | `0xcc6ed93c` | 6 | 2 |
| `icc_disable` | `0x74d48bc7` | `0x27418cd3` | 0 | 0 |
| `icc_enable` | `0xc2e72f1c` | `0xcc1483f4` | 0 | 0 |
| `icc_get_name` | `0x7029654e` | `0x36407823` | 0 | 0 |
| `icc_put` | `0xa5520429` | `0xc3da920e` | 15 | 12 |
| `icc_set_bw` | `0x912111d7` | `0x54401b7c` | 27 | 18 |
| `icc_set_tag` | `0xe96fdcf5` | `0x27eaa7a4` | 6 | 4 |
| `of_icc_get` | `0xa5fa9ca9` | `0xb1cf4f18` | 18 | 13 |
| `of_icc_get_by_index` | `0x0a768c2b` | `0x1e435f9a` | 0 | 0 |

Module counts per symbol overlap: their sum is 72 import instances, while the union
contains 27 modules. `icc_set_bw` alone covers all 27. Zero observed importers of the
other four exports means zero in this captured collection, not proof that no module
on any firmware uses them.

## What this does and does not establish

The experiment changes nine exports, while its seven-symbol restoration gate checks
the seven included in the source STG reference. The two additional changes,
`icc_get_name` and `of_icc_get_by_index`, have no captured importers. They add no
extra mismatches in this audit, but should be part of the explicit experimental
contract rather than omitted from the accounting.

Under normal enforced `CONFIG_MODVERSIONS`, these mismatches would cause a module
version check to fail. The pinned kernel's
[`kernel/module/version.c`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/kernel/module/version.c)
returns zero on `bad_version`. This is a conditional loader consequence, not an
observed new bootloop: the object-only ICC experiment has not been booted, and
these findings do not explain the historical NoMount reboot failure.

An upstream build script may contain a module-version-check modification, but this
alone does not establish that the running binary or the directly invoked Actions
Kbuild used it. The current workflow inspected here does not directly change
`kernel/module/version.c`. The consumer CRC evidence remains valid regardless of
whether a loader enforces the comparison.

This audit does not establish the compiler used to build the proprietary modules.
Module import CRCs can be copied from the provider's symbol-version table during
modpost. The pinned
[`scripts/mod/modpost.c`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/scripts/mod/modpost.c)
reads CRCs in `read_dump()` and emits required entries into `__versions` in
`add_versions()`. Therefore the imported CRCs identify an expected provider
contract; they do not uniquely identify a consumer compiler version or prove
complete structural ABI compatibility.

The manifest does not cover first-stage vendor_boot or odm modules. Its 593 captured
modules have no incomplete captures, but whole-device coverage remains
`PARTIAL_OR_UNVERIFIED`. A matched CRC does not prove every nested layout, function
semantic, or runtime behavior is correct; a mismatch does not by itself quantify
the ultimate functional impact of an unavailable module.

## Next useful research step

No additional full kernel build or phone experiment is necessary to establish the
observed CRC mechanism. Preserve the experiment and record the corrected decision.
Require zero new mismatches against captured consumers as an integration gate,
separately from STG comparisons. Continue causal analysis of the remaining 17
source-STG differences (LZ4, ZSTD, BORE sysctl, LRNG), first using existing source,
type evidence, and importer counts. Use an object-only probe when a concrete
unresolved type-graph difference requires it. Source-STG equality should remain
diagnostic evidence, not the sole acceptance criterion for this phone.
