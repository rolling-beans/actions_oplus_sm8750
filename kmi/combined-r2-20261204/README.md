# Combined R2: independent component composition, candidate-only CI

Owner-approved integration experiment: Clang r614150 (LLVM 23.0.1),
ccache-ECS 4be18dd2caa0679363f46b6b8676ea4f5a881847,
ZSTD 1.6.0 (916e8e70) and LZ4 1.11.1 (aa4647fa, repaired adapter).
The existing kernel, root, patches, VPNHide, AFDO profile and build tools
are unchanged. This is not a production or boot authorization.

## Evidence derivation

Verified SHA-256 of archived candidates and paired reports:
Clang run 47083113626, ECS run 47092188023, ZSTD reviewed run
47168032028, LZ4 linked run 47185917933. Reuse the successful control
job 144537711915 / artifact 15766539176 from the latter run. The same
historical linked table and control source manifests match the independent
experiments. Reparse raw BTF of all five samples using the same extended
35-type selection; Clang and ECS produce identical selected layouts.
LZ4 and ZSTD source/CRC/BTF delta sets are disjoint. Compose them against
the pinned control, with no arbitrary prefix allowlist.

The combined-r2-contract.json file binds the two full normalized export
tables (17453 entries each), exactly 16 old/new CRC pairs, all 35 selected
BTF shapes (four expected changes), exact full recorded source manifests
(37 deltas: 36 modified files and one added file, 45413 candidate
entries), all 67 object exports and five normalized genksyms type tables.
Clang's exact effective config is the expected new config: four
compiler identification values differ from control. Everything else,
including MODVERSIONS, AutoFDO, ThinLTO, BPF and cgroup constraints,
is unchanged. Both compiler binaries and all shared evidence fingerprints
are pinned.

The ECS Cmake version code reads the workflow GITHUB_SHA / GITHUB_REF_NAME
rather than the checkout's source revision in Actions. Therefore a
different ECS binary hash is expected even with the exact source pin.
Require the pinned ECS source, original build recipe and feature/version
text after validating its actual workflow commit stamp. Record and
verify the actual binary SHA-256 before and after the kernel build.
Do not pretend this is the previous bit-identical ECS binary, or claim
reproducibility of its downloaded build dependencies. Fresh cache
directories are used.

## Consumer and offline checks

Replay the retained 2026-12-03 private firmware snapshot against the
predicted full combined table. All 34360 imports match across 593 unique
modules, including 399 early-boot copies and the 125-module boot closure.
No direct references to any of the 67 library exports. This is a
prediction conditional on the actual compiled combined table matching
exactly, not a new phone capture or actual combined build result.

The original 88 infrastructure tests plus 21 new tests pass. Actionlint
passes. A composition fixture assembled solely from verified separate
artifact metadata passes 32 expected checks. It is not a combined
vmlinux or a synthesized successful CI artifact: no combined raw BTF
or Image exists yet. The ZSTD and LZ4 real artifact replays still pass
41/41 and 45/45, respectively.

## Workflow

Select combined-r2. It always fetches and verifies the immutable
control, then builds only the combined candidate. Existing profiles
retain their original selectors and recipe fingerprints; the explicitly
enumerated combined extension is also checked with its own raw recipe
fingerprint. Combined preflight checks exact source composition, host
test/port evidence, Clang and ECS provenance before compiling Image.
The resolved .config is checked before object compilation. After
linking, reparse actual BTF, object CRCs, genksyms records, final exports
and config. Any extra delta is blocking, including extra CRC changes
inside the libraries. Compare again with the same pinned control.
The original strict comparison remains visible (non-identical ABI).
No flashable ZIP, device writes, boot or installation. The existing
control expires on 2027-01-02; failure to retrieve or verify it is a
blocker, never an implicit fallback to a new control.
