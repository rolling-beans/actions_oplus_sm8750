# Actual Combined R2 CI result

Run 47209903321 at 331b8c4aef4a29a7bc8d8cbd25ffee1cb23c0feb
completed successfully. Both jobs succeeded; candidate only, no fresh
control job. Total elapsed time 27m55s. The pinned control is artifact
15766539176, successful control job of run 47185917933. Both new artifact
archives were downloaded and SHA-256 verified.

The actual ARM64 Image linked successfully and passed the exact composed
contract: 37/37 paired predicates, 18/18 historical and 18/18 preflight
predicates. All 17,453 exports match the predicted linked table byte
for byte (16 previously reviewed CRC changes). Exactly four selected
BTF shapes, 37 source paths, and four compiler identity Kconfig values
differ. The 48 ZSTD and 19 LZ4 object CRCs match their final providers.
There are no additional recorded deltas. The local independent paired
replay on the immutable control and actual candidate reproduces the
entire CI JSON report.

Replayed the retained private firmware inventory against the actual
linked table, not a predicted or synthesized candidate: all 34,360
imports resolve (29,900 vmlinux, 4,460 module-provided). All 593 distinct
modules, 399 early-boot copies, 125-module boot closure, and 570 loaded
names in the 2026-12-03 snapshot are covered. No direct library export
references. This is a replay of the retained snapshot, not a fresh
phone capture or a boot result. The public consumer report contains
aggregate results and public reference hashes only.

The source contract and Image hash are retained in ci-summary.json.
The experiment artifact contains evidence, not the Image binary or
a flashable ZIP. A release-candidate packaging/build step and device
runtime validation remain separate. The actual ccache-ECS binary hash
is recorded; it is not bit-identical to the earlier independently
built ECS binary. No runtime or complete reproducible-build claim,
device changes, flashing authorization, or production merge.
