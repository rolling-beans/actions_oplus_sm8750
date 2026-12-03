# R2-ZSTD: reviewed version-specific admission

The owner explicitly agreed to a narrow version-specific KMI exception after the
causal analysis, host interoperability tests and active firmware consumer audit.
This does not authorize flashing or boot, nor claim a current live firmware scan
inside CI.

The contract .github/scripts/zstd-reviewed-delta.json was derived from the exact
three archives of run 47107506419, verifying their SHA-256 against the retained
artifact metadata. The consumer report is pinned by SHA-256; it attests the
specific active-firmware snapshot read on 2026-12-03. Both complete normalized
linked tables are bound to that audit's original raw symvers hashes.

For zstd-160 only, require the exact measured 13 CRC pairs (including unchanged
provider, class, namespace) and full semantic export tables, unchanged config
and required options. The historical check marks the reviewed linked delta
provisionally admissible, pending the paired gate. Paired checks require the
exact 31 selected BTF shapes (the two known differences only), all 48 wrapper
object export CRCs matching linked providers, exact normalized genksyms type
tables for three objects, and exact captured source/tool/config fingerprints
for both variants. Existing source contract, host-test and external caller
checks remain. Consumer evidence must have all 34,360 imports matched on both
tables, coverage of 399 early-boot duplicates, and zero references to all 48
wrapper exports. No generic prefix whitelist or missing-data acceptance.

The generic strict compare() is unchanged. The final report preserves
comparison.pass=false and strict_identical_selected_btf=false for the reviewed
non-identical candidate. PASS means REVIEWED_ZSTD_DELTA, not bit-identical ABI.
All unexpected deviations, even within ZSTD, remain blocking. A changed firmware
or source/tool input needs a new review. The branch does not generate a
flashable ZIP. Inactive slot, arbitrary external/future modules, indirect
behavior and actual boot remain outside this admission.

Offline replay of the original run artifacts: 41/41 paired checks PASS;
historical check passes both variants using the exact prior reference config
and export table. Control profile still rejects the ZSTD candidate. Four
mutations of real replay inputs (wrong CRC, extra source, altered genksyms,
additional BTF type) rejected. 13 existing gate tests, 7 ZSTD source tests and
19 reviewed-delta tests PASS. Actionlint and diff checks passed. Fresh CI is
still required for the updated workflow; this is not a new kernel build.
