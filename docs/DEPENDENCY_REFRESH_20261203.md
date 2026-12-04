# Актуализация зависимостей OP13 — R0/R1

Статус: подготовлено для CI, не прошито; master остаётся неизменным.
База: 553f6ba0c671d80dbad25db8a4198818245eafe2. Последний успешный
master run 47049443563, artifact 15692434689. Артефакт 3.0.1 проверен
по фактическим файлам: все 17453 строки vmlinux.symvers побайтово совпали
с run 46900146268 (3.0.0). Это 17416 штатных + 37 VPNHide экспортов.
В эталоне CONFIG_SWAP=y и CONFIG_HZ=300; не менять настройки попутно.
Наличие successful build не является доказательством загрузки устройства.

## Проверенные кандидаты

| Компонент | Текущая сборка | Цель / вывод | Этап |
|---|---|---|---|
| AOSP Clang | r563880c, 21.0.0 | r614150, 23.0.1, Gitiles f2a51799ed27862d57ebe4e6411f4d6b41f89dd7, android17-qpr2-release | R1 |
| ccache-ECS | cached master.28f9d3b4, фактический вывод из журнала | 4be18dd2caa0679363f46b6b8676ea4f5a881847 | R1 |
| Codelinaro build-tools | старый cache key; фактический SHA не сохранён в историческом отчёте | 434f141b6d22a773a163fa9c707b19b4d254d989, та же ветка | R1 |
| LZ4 | 1.10.0 | 1.11.1, aa4647fad575d01a874aaaadcdbe8e6a40e072f5 | R2, отдельный kernel port |
| ZSTD | 1.5.7 | 1.6.0, 916e8e70b33317d469a41ee837e47317807815c8, официальный contrib/linux-kernel generator | R2, отдельно от LZ4 |
| BORE | 5.9.7 (с Android KABI adaptation) | stable 7.0.0; upstream 575c13bd2d8a0d96a2d445a87d5a71d20890b631; нет готового актуального 6.6 patch в просмотренном дереве; CachyOS 6.6 patch 5.7.3 старее нашего | R3, осознанный порт |
| LRNG | v60 | v60 — последний опубликованный upstream release на момент проверки | R3, обновление версии не требуется |
| Palazik kernel | 6.6.144 | 7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b, последняя найденная совместимая ветка 6.6.x OnePlus 13 | сохранить на R1; LTS/новая ветка отдельное исследование |
| VPNHide | 3.0.1 | e10c7fbed1c854fcc054626c88003195206ccea8, собственный KMI-патч, upstream PR #38 открыт | сохранить |
| GitHub Actions | v4 | на R1 оставить прежние major; checkout/cache/upload pinned to exact refs used by baseline; investigate upgrade separately | R4 |

Sources: official release APIs/repos lz4/lz4, meta/zstd, firelzrd/bore-scheduler,
smuellerDD/lrng, cctv18/ccache-ECS; Google Gitiles Android Clang prebuilts.
These are candidates, not proven Android/GKI-compatible ports.

## R0/R1: one variable per paired run

Select this research branch in existing Build Kernel AOSP workflow and choose
experiment=control first. The fixed build options are the previous ReSukiSU,
ThinLTO+AutoFDO profile with SUSFS, BORE, compression, NoMount and Droidspaces.
After a successful control choose clang-r614150 or ccache-refresh individually.
Each candidate run builds a fresh control and one variant serially; no release
or flashable ZIP is produced. The refreshed build-tools revision is now common
to all profiles and is checked against the historical linked reference in
control, not claimed as an independently isolated old/new tool comparison.

Other source refs are temporarily pinned to the snapshot inspected on
2026-12-03, not claimed as permanent dependency policy or proven historical
identities of every dependency. They are identical across each paired run.
Run 47056745623 (job 144081917897) stopped before compilation: the historical
Clang and build-tools caches restored, but the ECS cache key
ccache-ecs-Linux-084a7620 was absent and fail-on-cache-miss=true aborted the job.
The later BTF capture also failed because there was no vmlinux.

Cold recovery protocol: no Actions cache is required or restored.
The historical ECS binary's full source SHA was not attested and cannot
reliably be reconstructed from master.28f9d3b4. The new control explicitly
invokes Clang directly, downloads the pinned r563880c archive and fetches
build-tools at 434f141b6d22a773a163fa9c707b19b4d254d989. The clang profile
changes only Clang; the ccache-refresh profile enables the pinned current
ECS wrapper. That comparison tests the new wrapper versus direct compilation,
not old versus new ECS performance. Compiler invocation and ECS identity
are recorded and enforced. The previous historical linked/config reference
and all KMI/BTF gates remain unchanged. No object or ThinLTO cache is restored
or saved; compiler_check=content and no sloppiness for the ECS profile.
The exact AutoFDO profile is pinned to Gitiles dcc8e08642a58534aec94343b89a2a2a584f597b,
SHA256 2aa4fc6ef2ff1b886e646ed29fb53a524b77b9ed74ff862bed880a1832ff7d3f.

## Gate

1. Download exact historical artifact, verify SHA256 of full config and
   vmlinux.symvers and backend revision before the expensive build.
2. Build full Image with intended config, no old object/LTO cache.
3. Require equality of all 17453 linked export records, including CRC,
   export class and namespace, not merely an equal count. Any difference
   is retained for analysis. No automatic allowlist or CRC override.
4. Require exact effective Kconfig selections; for Clang only four
   compiler-identity fields may change automatically. Other changes fail.
   MODVERSIONS, VPNHIDE, BTF, ThinLTO/AutoFDO required; parser, CFS bandwidth
   and PIDs controller disabled as in reference.
5. Extract BTF from ELF read-only, save raw section and normalized layouts of
   selected scheduler, task, cgroup, networking, BPF, block, memory and
   compression structures. The paired gate compares selected layouts,
   requires expected source identities/content hashes and unchanged other
   tools. BTF IDs are not treated as layout identities.
6. Only a selected tool actually differing from control can be reported
   PASS; unchanged tool is NO_CHANGE. Neither result authorizes flashing.

The historical artifact is retained by GitHub temporarily; its expiration
is a blocker, not permission to substitute a different reference.
Cache deletion is no longer a blocker; immutable source downloads must succeed.
Module-import compatibility is inferred only relative to the equal linked
table and earlier 593-module/34353-import evidence, not a fresh independent
module scan. Selected BTF comparison is not complete nested KMI/ABI proof.
A later device-admission gate must cover actual firmware consumers, relevant
layout gaps, boot-critical behavior and a separate user-approved boot test.

## R2/R3: source ports

Do not replace kernel libraries with user-space source tarballs. For ZSTD,
use official contrib/linux-kernel/Makefile, compare generated 1.6.0 kernel
sources to our 1.5.7 wrapper and Android changes, run its tests, build
affected objects, then full Image. For LZ4, inspect API, allocator/workspace
contracts and kernel-specific consumers; prior 1.10.0 experiment proved
real stream-layout changes, so CRC equality alone is insufficient.
For BORE, preserve Android KABI reserved slots and check scheduler/ICC and
module consumers; do not apply 6.12/6.18 BORE patch blindly to 6.6.
Future profiles and pins are subject to measured results. R2-ZSTD is now
implemented as an experimental candidate below; no port is admitted for flashing.

No phone access or system change is part of this experiment.

## R1 results (2026-12-03)

- Control: run 47060356735, PASS; historical 17,453 linked records and config.
- Clang r614150: run 47083113626, paired report artifact 15711170851, PASS.
- Current ECS wrapper: run 47092188023, paired report artifact 15715338358,
  PASS, all 17,453 exports and selected BTF layouts unchanged. This compares
  ECS against direct Clang, not old vs new ECS or warm-cache performance.
- Build-tools 434f141b validated in control, not a separate A/B of old tools.
- Neither simultaneous Clang+ECS nor device boot has yet been tested.

## R2-ZSTD: 1.6.0 source-only preflight and independent CI profile

The new `zstd-160` profile retains the R1 direct Clang 21 control and other
sources/tools unchanged. It performs two builds, not a combined upgrade.
The candidate imports the official Meta kernel generator output at
916e8e70b33317d469a41ee837e47317807815c8, not the userspace library.
The existing ZSTD 1.5.7 patch is first applied unchanged by the workflow
to preserve the crypto wrapper's compression level and other existing changes.

The actual 1.5.7 tree was reconstructed from 57 source files verified
against the pinned kernel Git blobs, and the same adapted patch from
mrcxlinux/kernel_patches@bb66b906. The 61 resulting relevant file hashes
matched the successful R1 control artifact 15712463648 exactly.
The reviewed candidate has 62 files including crypto/zstd.c unchanged;
33 files differ including one added file (bmi2.h), no deletions.
The common/compress/decompress kernel wrappers and lib/zstd/Makefile are
byte-identical to the current port. The public wrapper declarations are
unchanged; documentation now specifies a stricter literal buffer contract.
The two deliberate adaptations are the existing 6.6 asm/unaligned.h
include and the existing ZSTD_NO_INLINE block in zstd_opt.c. The new
upstream BMI2 handling is retained rather than copying the old x86-only
header; native arm64 compile is still required. Upstream now checks CDict
allocation before initialization itself; the older redundant guard is not
transplanted to the refactored implementation. Crypto wrapper unchanged.

Exact hashes for original baseline, official generated output and adapted
candidate are in .github/scripts/zstd-r2-contract.json. The adapter rejects
unreviewed inputs, file-set or content drift, and changes outside the scoped
ZSTD files. Source scan blocks any unreviewed external C/H reference to
zstd_compress_sequences_and_literals or ZSTD_compressSequencesAndLiterals
(excluding library implementation and its headers) because 1.6.0 requires
litCapacity >= litSize + 8. This does not inspect proprietary binary modules,
nor prove no unobserved runtime consumer; no flashable artifact is emitted.

Local evidence on VPS:
- Official generation and host kernel-wrapper tests (native host and x86
  configuration, F2FS, Btrfs, unzstd, macro and static tests): PASS.
- The same tests on adapted candidate using a host-only asm/unaligned.h stub:
  PASS. Host tests are not arm64 kernel tests.
- Literal contract regression via public wrappers: 0 and 7 extra bytes
  rejected with workSpace_tooSmall, 8 bytes accepted, 4096 bytes round-trip.
- Clean generator -> adapter reproduction and local scoped source apply: PASS.
- Expanded BTF layout reader verified against the real R1 reference raw BTF:
  31 selected types, all 9 required ZSTD structures found.
- Strict gates and source tests plus workflow lint checked locally.

CI repeats generation, source hashes and host tests, scans callers in the
fully prepared kernel tree, compiles all three exporting ZSTD objects with
KBUILD_SYMTYPES=1, retains .cmd/.symtypes, and verifies all 48 source-defined
object exports against the final linked records. Both builds capture nine
ZSTD layouts and all previously selected types. The paired compare requires
exact source-scope delta and all unrelated source/tool inputs identical.
The prior historical CRC/config gate is unchanged: any new difference,
including a plausible private-type change, is FAIL until independently
investigated. A paired report is attempted even when the candidate's
historical comparison fails, so object/BTF/CRC evidence is not discarded.
No allowlist, CRC manipulation or ABI override. R2-LZ4 and R3-BORE remain
separate future ports. Kernel 1.6.0 CI, actual module consumers and boot
compatibility are not yet established.

## R2-ZSTD result: 47107506419

The candidate ARM64 Image built; strict admission intentionally failed (13 compression CRC changes, two real private type layout changes, no config change). Offline causal replay reproduced 96/96 object CRCs and the exact delta using only two measured changed type records. Historical 593-module aggregate matches all affected names and old CRCs, zero observed importers; no fresh scan because device was offline. Host cross-version/dictionary tests: 108 cases, 216 encodes, 432 decodes PASS; compression workspace +8 bytes, DDict +8 bytes. See [R2 diagnosis and reproducible evidence](../kmi/zstd-r2-20261203/README.md). Strict gate unchanged; no admission or flash authorization.

### R2-ZSTD fresh firmware consumer coverage

Authorized read-only capture of the currently active firmware found 498
vendor_dlkm and 95 system_dlkm modules, plus 399 vendor_boot copies that
were all byte-identical to their normal-file counterparts. Active boot has
no ramdisk; init_boot and scanned ODM contain no modules. All 593 distinct
ELF binaries independently checked against kmod: 34,360 required CRC
records, zero mismatch in either linked table. All 33,767 undefined symbol
references versioned, no direct ZSTD/FSE/HUF references. First-stage
normal load dependency closure 125 modules, 5,439 CRC records, zero
unresolved/mismatched; all 399 ramdisk modules 19,142 records, zero
mismatch. All 570 loaded names accounted for. See
[live consumer audit](../kmi/zstd-r2-20261203/live-consumers/README.md).
Coverage is the current active firmware, not future modules or inactive
slot. Strict historical gate unchanged; no boot test or flash authorization.

### R2-ZSTD reviewed delta admission

Owner-approved version-specific gate binds the exact 13 observed CRC pairs,
both complete linked export tables, 31 selected BTF shapes including the two
measured differences, 48 object exports and normalized genksyms tables,
source/tool/config fingerprints, and hash-pinned current-firmware consumer
report. No generic change to strict compare(); raw strict mismatch remains
visible. Offline replay of run 47107506419: 41/41 paired checks PASS under the
reviewed rule, four real-artifact mutations rejected; 19 new unit tests PASS.
[Admission evidence](../kmi/zstd-r2-20261203/admission/README.md).
Fresh CI and separate boot authorization still required.

### R2 LZ4 1.11.1 independent preflight

Pinned upstream aa4647fa, host cross-version preflight passed. The new lz4-1111 profile runs strict independent ARM64/KMI comparison with exact four-file source scope, explicit assembly hashes, object-level CRC evidence and required LZ4 BTF coverage. No ZSTD exception and no flashable output. [Preflight evidence](../kmi/lz4-r2-20261203/preflight/README.md). Fresh CI and device tests pending.

### R2 LZ4 first ARM64 attempt: compiler macro repair

Run 47178204507: control PASS; LZ4 candidate failed at object compilation
because of the kernel current and noinline macros. Reproduced both errors
locally using the exact artifact-matching source and actual macro
definitions in the test stubs. The fix is limited to 17 identifier
renames and the reserved __noinline__ attribute spelling in lz4.c. Full
host preflight and all 52 tests PASS; the strict KMI gate is unchanged.
[Repair evidence](../kmi/lz4-r2-20261203/macro-repair/README.md).

### R2 LZ4 linked result and control reuse

Run 47185917933 built both Images; three HC CRCs and two BTF shapes
fail the strict gate. Original genksyms replay reproduces 38/38 CRCs,
with the single LZ4HC_CCtx_internal record sufficient to reproduce
the delta in both directions. All 34,360 captured firmware imports
match both linked tables. Minimum HC allocation remains unchanged.
The LZ4-only reuse_lz4_control input defaults true and pins verified
control artifact 15766539176; 28 evidence hashes, recipe and source
and tool provenance checks are required. Offline comparison with
the reused control reproduces the original strict rejection; 66 tests
PASS. Fresh reuse CI not yet tested. No ABI exception introduced.
[Linked review and control reuse](../kmi/lz4-r2-20261203/linked-review/README.md).

### R2 LZ4 exact reviewed delta admission

Owner-approved LZ4-only rule binds exactly the three measured HC CRC pairs,
two measured BTF shapes (35 selected layouts total), both complete linked
tables, 19 object CRCs, genksyms type tables, exact source/tool/config
and caller evidence, unchanged recipe, and hash-pinned consumer replay.
All 34,360 stored module imports match both linked tables, including the
separately resolved first-stage cohorts. Re-evaluation of run 47185917933:
44/44 original-pair and 45/45 pinned-control checks PASS; 12 real artifact
mutations rejected. All 88 infrastructure tests PASS and ZSTD remains 41/41.
No fresh CI compilation, device or flash action. Strict equality remains
false and visible. [Admission evidence](../kmi/lz4-r2-20261203/admission/README.md).

### R2 combined candidate-only experiment

Profile combined-r2 composes independently reviewed Clang r614150,
ECS 4be18dd, ZSTD 1.6.0 and LZ4 1.11.1. Expected disjoint changes:
16 CRC pairs, four BTF shapes, 37 source files, four compiler identity
config values. Full recorded source/linked/BTF tables and 67 object CRCs
are predicted and bound to the exact prior artifact evidence. All 34360
stored firmware imports match the predicted table. Reuse immutable LZ4
control artifact 15766539176; no new control build. ECS source and
version/feature provenance fixed, actual binary hash recorded because
the workflow head is embedded in its version. 109 tests, 32 predicted
fixture checks, actionlint, original ZSTD 41/41 and LZ4 45/45 replays PASS.
Actual combined ARM64 build pending. [Composition evidence](../kmi/combined-r2-20261204/README.md).

### R2 combined candidate: actual CI PASS

Run 47209903321 (331b8c4a) passed all 37 paired, 18 historical and 18
preflight predicates. Candidate-only execution 27m55s; reused control
15766539176. Actual linked table is byte-identical to prediction:
17,453 exports, exactly 16 reviewed CRC pairs, four BTF changes, 37
source deltas and four compiler identity config changes. Local replay
reproduces the full CI report; all 34,360 retained firmware imports
match the actual table. [Actual CI evidence](../kmi/combined-r2-20261204/actual-ci/README.md).
No flashable artifact, fresh device snapshot, boot test or production merge.

### RC1: gated installation artifact

Dedicated branch release-candidate/combined-r2-20261204 integrates
the tested combined-r2 recipe, with the original build fingerprint
unchanged. Candidate-only; full KMI gate before Image transfer and
independent verification before packaging. AnyKernel3 fcb882be matches
all 12 files and modes in the preceding master ZIP. No optional module
payload, automatic release or Telegram. 129 unit tests, actual 37/37
CI replay, exact installer checkout and synthetic packaging integration
PASS. Fresh RC CI and actual boot testing remain pending.
[RC1 packaging contract and plan](../kmi/combined-r2-20261204/rc1/README.md).

### RC1 actual package: verified PASS

Run 47234323705 (4940028c) succeeded; all four artifact ZIP hashes,
37/37 KMI predicates, final installation ZIP and all 12 installer
members independently verified. Packaged Image equals approved transfer
byte-for-byte. The actual RC1 export/source/config fingerprints equal
the prior combined-r2 result; raw BTF differs while selected reviewed
layouts match. All 34,360 retained firmware imports resolve.
[Actual RC1 evidence](../kmi/combined-r2-20261204/rc1/actual-ci/README.md).
Artifact 15790871284, expiry 2027-01-03. No phone change or boot test.

### RC2: VPNHide Next 3.1.0

Upstream PR 38 is merged; e7e217c4 (v3.1.0) is equivalent to our
patched 3.0.1 plus release version constants and module metadata.
Only the copied UAPI header changes in kernel sources. Both RC and
master AOSP switch to the exact upstream release without the local
e10c7fbe patch. RC2 retains the original CRC/BTF contract, requires
the exact additional source and provenance changes (38 total source
deltas), and reuses the immutable control through a narrowly checked
recipe transition. 132 infrastructure tests and 32 injector tests
PASS; fresh RC2 build pending.
[RC2 transition evidence](../kmi/combined-r2-20261204/rc2/README.md).

### RC2 actual package and device preflight

Run 47328871879 passed all 38 conditions; verified all four artifact
hashes and exact packaged Image. All 34,360 retained firmware imports
resolve. Live read-only recheck matches all 593 mounted module files
and 570 loaded names in the previous snapshot, same boot. Embedded
configuration matches the old kernel except compiler identity; the
existing IPv6_NAT_FIX.patch explains the deliberate IKCONFIG reporting
difference. No slot/recovery/backup check or phone modification.
[RC2 verification and baseline](../kmi/combined-r2-20261204/rc2/actual-ci/README.md).
