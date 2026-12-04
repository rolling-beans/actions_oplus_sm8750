# Production dependency refresh — 2026-12-04

Promote the runtime-tested RC2 recipe into the normal AOSP workflow on
master (rather than merging the research-only workflow). The existing
25 dispatch inputs, defaults, regular artifacts, optional GitHub release,
Kasumi build, and Telegram behavior are retained.

## Reviewed inputs

- Kernel 6.6.144: 7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b
- LLVM r614150 / 23.0.1, prebuilts f2a51799ed27862d57ebe4e6411f4d6b41f89dd7
- ccache-ECS 4be18dd2caa0679363f46b6b8676ea4f5a881847
- ZSTD 1.6.0 (916e8e70b33317d469a41ee837e47317807815c8)
- LZ4 1.11.1 (aa4647fad575d01a874aaaadcdbe8e6a40e072f5)
- VPNHide Next 3.1.0 (e7e217c4dae75d567c1097d3dcee69ec0c37c0e8)
- Existing AutoFDO, ThinLTO, BORE 5.9.7, LRNG v60, LZ4KD, BakaSU,
  NoMount and other pinned RC2 source/tool revisions. Pin the already
  tested sources for the normal ReSukiSU-labelled build. Other KernelSU
  choices retain their existing setup paths.
- AnyKernel3 fcb882bee47bba5efd4076f8d5c2a00609c533fd

The reviewed source adapters reconstruct the 1.10.0/1.5.7 baseline,
validate exact inputs, apply the reviewed ports and run host tests.
Use new object/LTO cache namespaces, compiler_check=content, no unsafe
sloppiness flags, and a fresh build of the exact ECS revision. No reused
unattested toolchain or ECS executable cache.

## Remove IPv6_NAT_FIX reporting patch

Do not apply IPv6_NAT_FIX.patch in either Build Kernel AOSP.yml or
Build Kernel.yml. The IP_SET and IPv6 NAT Kconfig requests remain.
This patch only rewrites CONFIG_IP6_NF_NAT in the embedded config_data
before gzip compression, not the actual Kconfig used for compilation.

Independently retrieved kernel/Makefile at the pinned kernel revision.
Its SHA-256 is 7b70fc48af78360baf7c2247c5d6286ea34e2bc56c025ab850d624e9eee47c28.
Applying the original pinned IPv6_NAT_FIX.patch reproduces the exact
RC2 source SHA-256 47e652fab4624987d1080145009b26384c2b8c276ebc5e5c7574dde7870c7602.
The initial projection replaced this file hash but overlooked
`kernel/Makefile.orig`, a backup emitted by patch because the hunk applied
at an offset of -1 line. That backup is included by the existing Makefile*
manifest glob. The corrected production source manifest replaces the
one Makefile hash and removes exactly that backup entry. The expected
build config, all
17,453 linked export records, selected 35 BTF layouts and 67 library
object CRCs remain unchanged. The expected new Image must expose the
actual build .config byte-for-byte, with CONFIG_IP6_NF_NAT=y for the
default configuration. No CRC substitution or new ABI exception.

## Gate and evidence

production-refresh-contract.json binds the actual RC2 build
[47328871879](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/47328871879)
and the exact two-entry source transition. This avoids depending on
expiring historical Actions artifacts or rebuilding the control.
The default profile is classified from all kernel-affecting input
values; publication and external Kasumi LKM inputs do not change the
kernel profile. All other combinations remain available, with integrity
checks and explicit OTHER_INPUTS_INTEGRITY_ONLY status rather than a
claim of reviewed KMI compatibility. The package comment records the
gate status and Image hash. A failed gate prevents packaging.

The full exact default gate checks prepared source identity, resolved
Kconfig, tools, host port evidence, final linked exports, selected BTF
and the five genksyms type tables. It also checks the actual ARM64
Image's embedded IKCONFIG against the true final build .config and
binds the packaged Image to the verified digest. Fresh CI is required
to establish the projected production result. Local validation: 47
unit tests, AOSP actionlint, actual RC2 linked/config/port evidence
replay, exact reconstructed Makefile transition, rejection of an
unexpected source, rejection of RC2's old disguised IKCONFIG, and a
nonbootable synthetic truthful-IKCONFIG parser fixture. The old
unused undefined ksu_version output was removed in the AOSP workflow;
the non-AOSP workflow retains its existing unrelated lint diagnostic.

## Runtime scope

RC2 loaded on PJZ110 with Clang 23.0.1, VPNHide backend 30100,
570 modules, SELinux Enforcing, 12 core services and no observed
unknown-symbol/version-mismatch errors. Two SPMI probe failures
(PMD802x SID 4 and PM8010 N SID 13) were reproduced on both stock
crDroid control boots with the same register 0x104, status 0x3 and
-EIO. Relevant driver module hashes and the 215-node SPMI DT subtree
were unchanged. This excludes an RC2-specific cause, not the
underlying hardware/firmware cause. NoMount's post-stock-test problem
was a persistent safe-mode flag created by its attempted fallback LKM
load on stock. With owner approval, that flag was renamed rather than
deleted. After the owner rebooted RC2, NoMount 23 (807) initialized,
injection completed and 15 active redirection rules were present.

References: [RC2 evidence](https://github.com/rolling-beans/actions_oplus_sm8750/tree/6b0786a090fbec735f02fb04c98e34eb42dd06c1/kmi/combined-r2-20261204/rc2/actual-ci).
The research and RC branches stay intact. The new production Image
has not yet been boot-tested. Runtime compression/long-duration
stability are not established by this admission.

## First production CI: preflight correction

Run 47372115329, commit 7733f79, failed before Image compilation.
23/24 preflight predicates passed; only exact_prepared_source_manifest
failed. Diagnostic artifact 15861810991 (SHA256
a3884fcf23dec4de4bb7d60fbc5d3f519af9f1dc3d634e3714709ceeeee19fdc)
was downloaded and verified. Comparing the complete actual RC2 and
production manifests gives exactly two differences: restored
kernel/Makefile, and disappearance of kernel/Makefile.orig. The latter
was independently reproduced by applying the original pinned patch
to the original Makefile; its backup SHA256 equals the original
Makefile SHA256. The predicted corrected manifest matches every
actual file and hash (45,412 entries, canonical SHA256
6a24a5a32e63d10aeb09ac5546546f0768e57769bceb2cc4842bdfea574a0c12).
The gate still checks all files, including unrelated backups. It also
requires absence of this specific obsolete backup. No changes to
workflow, toolchain, kernel configuration, linked CRC/BTF/object
contracts, or compilation parameters. Fresh CI still required.

## Dynamic source policy (master)

The owner requested restoration of upstream updates. AOSP CI resolves
six moving inputs exactly once per run: BakaSU main, SUSFS
gki-android15-6.6, NoMount dev, Baseband Guard master, AutoFDO
android15-6.6 (the GKI sample profile), and the latest stable published
VPNHide Next release. Subsequent checkout/download uses the resolved
commit, not a moving URL. The pinned BakaSU policydb.len compatibility
helper remains fail-closed. VPNHide uses upstream injection and runs
its Python injector tests; the old local patch is not reintroduced.
AutoFDO must still decode, parse with llvm-profdata, and reach LLD.
The old profile hash and backend revision are references only.

Kernel source, underlying patch collections, LLVM, ECS, build-tools,
LZ4/ZSTD port inputs and AnyKernel3 remain pinned. Existing 25 workflow
inputs are unchanged. The full actual prepared-source manifest,
revision list and top-level hashes are retained for diagnosis, not
required to equal the old RC2 source snapshot. Source identity is
verified against each run's resolution; the known IKCONFIG reporting
patch stays disabled. LZ4 caller scans still reject private-state and
removed-helper references; exact library source/host-test contracts
remain enforced. The default input combination still requires the
actual resolved .config, linked exports/CRCs, selected BTF and 67
library object CRCs to match the reviewed contract. A new upstream
version with an ABI/config difference must be reviewed before
packaging; source-only changes do not by themselves block it.
Other input combinations retain the prior integrity-only scope.

Logs: dynamic-resolved.json records requested ref and resolved SHA;
dependency-versions.json records actual commits, trees, committer
dates, git describe, history depth/count when available, tool versions,
binary/profile hashes, VPNHide release and versionCode, NoMount source
driver version, and optional components. dependencies.log is printed
to CI, written to the step summary, preserved in the diagnostic and
separate dependency-versions artifact, and appended to the AnyKernel3
ZIP comment (including actual installer commit). The final JSON
adds native version lines from the actual Kbuild log. BakaSU artifact
naming now uses the actual Kbuild driver version code instead of the
obsolete +37185 calculation. Dynamic versions are not runtime-tested
by source resolution or a matching ABI check.

The last fixed-source production run 47393805381 passed its complete
gate, including truthful embedded IKCONFIG with CONFIG_IP6_NF_NAT=y.
Verified its diagnostic ZIP, then independently replayed linked/config/
port checks and extracted its actual driver version 35294 from Kbuild.
Local dynamic-policy tests and actionlint pass. Real upstream resolution
on 2026-12-04 selected BakaSU 8b98ae91, SUSFS 4f030429, NoMount 588906ee,
BBG a5b57f15, AutoFDO branch commit 79b0613b, and VPNHide v3.1.0 e7e217c4.
The resolved AutoFDO profile is still byte-identical to the previous
sample (SHA256 2aa4fc6e..., 3426960 bytes). This is a local resolution
smoke test, not the next CI run or a new successful kernel compilation.
