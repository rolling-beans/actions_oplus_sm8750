# R2-LZ4 reviewed admission (offline replay)

The owner agreed to a version-specific reviewed exception for the measured
three HC CRC pairs and two BTF shapes. No further source change to LZ4,
kernel config, patches, or toolchain is introduced. Generic strict comparison,
ZSTD review, and all non-LZ4 profiles retain their previous admission rules.
The strict comparison continues to report non-identical ABI.

## Evidence contract

The LZ4 review contract is .github/scripts/lz4-reviewed-delta.json. It
binds both full normalized linked export tables (17453 entries each),
the exact three old/new CRC pairs and unchanged export metadata, 35
selected BTF layouts including LZ4HC_CCtx_internal and LZ4_streamHC_u,
all 19 object/linked CRCs (independently reparsed from .cmd files), both
normalized genksyms type tables, exact source and tool evidence, effective
config and port source/caller inventories, and the original build recipe.
The three CRC changes were causally reproduced in both directions in the
linked-review record. No CRC values are forged or overridden.

The existing immutable control pin remains valid. Its recipe fingerprint
is unchanged; only the extra test invocation is added to the workflow before
the kernel build recipe. Fresh same-run control is still selectable.
A different input, type, CRC, source caller, or tool requires review rather
than an automatic broader exception. The host test report must match all
reviewed test semantics, with measured host stack frames bounded at 8192
bytes rather than requiring identical GCC-specific stack numbers.

## Firmware consumers

replay_lz4_consumers.py compares the exact two linked tables against the
previously captured private module inventory. The report
.github/scripts/lz4-reviewed-consumers.json contains aggregate counts and
public reference hashes only. It binds the original 2026-12-03 firmware
snapshot report by SHA256. All 593 unique modules, all 399 early-boot
copies, the 125-module normal first-stage load dependency closure, and
570 loaded names were checked again against both LZ4 tables. All 34360
unique-set imports resolve; no direct LZ4 references and no incomplete
snapshot parses. This is replay of a retained snapshot, not a new phone
capture. No proprietary modules, names, private hashes, or identifiers
are published.

To reproduce the consumer report locally, use the authorized private
snapshot directory (module-audit-private.json, file-hashes-private.json,
boot-and-loaded.txt, sources/vendor_boot/lib/modules/modules.load and
modules.load.recovery), the original public audit JSON, and the two
verified CI evidence directories. Run replay_lz4_consumers.py SNAPSHOT
PRIOR_PUBLIC_AUDIT CONTROL_EVIDENCE CANDIDATE_EVIDENCE OUTPUT. The script
emits only aggregate results.

## Re-evaluation of existing artifacts

All three archives from CI run 47185917933 were verified against their
recorded SHA256 and every extracted control/candidate evidence file
matched the corresponding archive member. The original control historical
report was reproduced byte-for-byte; the old candidate's historical
report was re-evaluated in a local copy with the new rule. Both modes
passed: 44/44 using the original same-run pair and 45/45 using the
explicit pinned control (15/15 provenance preflight checks).
Twelve real-artifact mutations were rejected, including a changed reviewed
CRC, added export, unexpected/altered reviewed BTF shape, source drift,
wrong object CRC or type record, changed compiler hash, source caller,
missing host test count, config drift and a changed pinned control.
All 88 infrastructure tests pass (22 new LZ4 reviewed-admission tests).
The previous ZSTD archived evidence replay remains 41/41 PASS.

The old GitHub run's failure status is not changed. The new admission is
an offline re-evaluation of the existing compiled candidate, not a new
CI build. Candidate-only reuse in Actions has not yet been executed.
The historical source manifest does not prove complete build-input or
bit-for-bit Image identity. Actual ARM64 NEON runtime behavior, combined
ZSTD+LZ4 changes and boot remain untested. No flashable ZIP, device
changes, or flashing authorization.
