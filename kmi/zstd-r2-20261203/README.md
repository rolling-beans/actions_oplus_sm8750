# R2-ZSTD 1.6.0: diagnosis of rejected candidate

Run [47107506419](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/47107506419), workflow 9c5a6e91. Both ARM64 Images compiled. The port source/host gates, all 48 object exports vs linked records, and exact Kconfig passed. The deliberately strict historical and paired gates rejected 13 CRC changes and two BTF layout changes. No gate has been weakened.

## Cause

All three exporting translation units have the same direct export declarations between the two builds. Common and decompress .symtypes are identical. In compress .symtypes (126 records) exactly two records differ: removal of int bmi2 from s#ZSTD_CCtx_s and enlargement of partitions[196] to partitions[196 + 1] in t#ZSTD_blockSplitCtx. All 13 changed CRCs are compression wrappers. No symbol was removed or added; 17,440 of 17,453 linked records are identical.

Reused the original unmodified pinned genksyms CRC engine with the previous offline replay harness. Reproduced 96/96 actual object CRCs (48 in each build). Substituting either changed record alone changes 13 CRCs, matching only 12/25 target compression CRCs; substituting both reproduces 25/25 in both directions. This is diagnostic replay only; no kernel CRC, genksyms code or Module.symvers edited.

ARM64 BTF: ZSTD_CCtx_s remains 5264 bytes but 49 -> 48 fields; requestedParams shifts from byte 16 to 8, and blockSplitCtx grows from 1496 to 1504 bytes. ZSTD_DDict_s grows 27352 -> 27360 bytes, adding dictHeaderSize at byte 24. DDict remains opaque in decompress genksyms records, so its changed layout does not change those CRCs. See summary.json and paired artifact.

## Consumers and memory contracts

All 13 names AND their previous CRCs exactly match the historical 2026-11-29 ZSTD import analysis (593 captured vendor/system_dlkm modules, 34353 import records, zero observed importers of those 13). This is reuse of historical aggregate evidence, not a new scan. First-stage vendor_boot and odm coverage remains unverified. Device was offline over Tailscale, SSH timed out. No device change.

The unchanged crypto/zstd.c queries workspace size from the linked library before allocating. A built-in caller that obtains the size from the matching implementation is not equivalent to a precompiled consumer assuming a fixed size or embedding private types. The literal buffer +8 requirement is enforced in 1.6.0; CI found no unreviewed external C/H references to that API in the prepared kernel tree.

Host test: exact CI-matching source inventory (61 old / 62 new files including the unchanged crypto wrapper) compiled into two host libraries with upstream kernel test stubs. 108 cases, 216 encodes, 432 verified byte-for-byte decodes (same-version and both cross-version directions), including 4/16/64/128 KiB, levels 1/3/7/12/19/22, zero/repetitive/random/mixed input and raw/trained dictionaries. All passed. Host cctx and cstream workspace bounds +8 bytes for every measured case; dctx and dstream bounds unchanged. DDict sizeof +8 bytes for raw and trained dictionaries. This is finite host coverage, not ARM64 runtime, performance, or device boot evidence.

## Reproduction and data

- GitHub CI archives: control 15721850600, candidate 15724495254, paired 15724067150; SHA256 in summary.json.
- causal-replay.json: original engine input hashes, actual record delta, all replay outputs and historical import match.
- host-cross-version.json.gz: all measured results (uncompressed SHA256 in summary.json).
- zstd-cross-version.c and run-zstd-cross-version.py: host test harness and runner. Prepare host/157 and host/160, each containing linux/ (exact sources from zstd-r2-contract.json, excluding crypto/zstd.c) and test/ (Makefile and include stubs from pinned 1.6.0 contrib/linux-kernel/test; host-only asm/unaligned.h alias including linux/unaligned.h). Build liblinuxzstd.a via make -C host/<version>/test -j2 liblinuxzstd.a CFLAGS='-O2 -Wall -Wextra -Werror'. Compile harness using gcc -O2 -Wall -Wextra -Werror -Wno-deprecated-declarations -Ihost/<version>/linux/include -Ihost/<version>/test/include zstd-cross-version.c host/<version>/test/liblinuxzstd.a -o host/<version>/test-api. Run python3 run-zstd-cross-version.py <absolute host-parent directory>. Dictionary trainer uses system libzstd 1.5.7; trainer version and dictionary digest recorded.
- replay_genksyms.c and replay_symtypes.py: prior offline harness copied unchanged. Compile with pinned scripts/genksyms/genksyms.c and genksyms.h from 7c4d3772. Replay each of the three captured .symtypes files against corresponding .o.cmd. For the compress object, use --replace-json with the exact two definitions from the other capture (and reverse), or separately use either record. Verify all object CRCs before using the replay.

## Disposition

DIAGNOSED_KMI_REJECTED_PENDING_CONSUMER_COVERAGE. Do not mask actual layout changes by restoring old CRC values. Keep strict gate and no flashable output. Next: refresh current firmware module import evidence, include all affected public APIs and first-stage vendor_boot/odm where accessible, inspect any consumers' memory/behavior assumptions. Only after explicit review of residual risks consider a version-specific admission rule for the exact measured deltas, preserving rejection of unrelated changes; separate runtime/boot authorization required. No claim of whole-device compatibility.
