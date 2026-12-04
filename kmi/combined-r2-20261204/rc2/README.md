# RC2: VPNHide Next 3.1.0 upstream transition

Upstream PR 38 merged as d18ba7c3419d666477cf3c72795ecc10bdd42674.
Tag v3.1.0 resolves to e7e217c4dae75d567c1097d3dcee69ec0c37c0e8.
Reconstructed e10c7fbe + the exact local patch
(sha256 6db857d358a153ead1bca1ef78cc4239174fb41f5f49f02ea381612b2ef7591c):
patched tree 52159575ff95ca05c3946c3c438af75d4f03a5fe. Compared with
the release tree fc63a743ed7118eb603f8ca73c6e8b9fc9df56fb, only four
files differ: kmod and kpatch version constants and module metadata.
The KMI header isolation and injector implementation are byte-identical.
All 32 upstream injector tests pass. Only security/vpnhide/vpnhide_uapi.h
changes in the prepared kernel (versionCode 30001 to 30100).

Both master AOSP and the RC workflow fetch the exact upstream release
commit/tree and check both KMI headers and the UAPI header. The local
e10c7fbe patch is no longer applied and is removed from these branch trees.
The older archival bc554480 patch is retained. The immutable historical
control and the research branch are unchanged. The control recipe
projection accepts only the literal reviewed integration step replacement
and the exact patches tree after removing the superseded patch. RC2
requires the actual new recipe fingerprint, the exact new backend
identity files and source manifest, the original 16 CRC pairs, four BTF
changes and unchanged effective configuration. There is one extra
source delta (38 total) and one extra final gate predicate (38 total).
No new ABI exception is introduced.

All 132 infrastructure tests and 32 upstream injector tests pass.
RC workflow actionlint passes. The master workflow retains the existing
actionlint diagnostic for undefined steps.ksu_version (identical before
and after); no unrelated workflow repair. The old RC1 metadata is rejected
by RC2. The explicitly projected source/provenance fixture passes 38
checks on prior linked metadata, and three injected source/provenance
mutations are rejected. This is not a new successful compilation.
Fresh RC2 CI must independently pass the full contract before packaging.
The package is labelled RC2. No fresh control, optional modules, release
publication, device write, boot or flash authorization.
