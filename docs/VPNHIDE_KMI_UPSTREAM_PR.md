# fix(kpatch): avoid changing existing symbol CRCs through public headers

## Problem

The in-tree injector includes `linux/vpnhide.h` in existing kernel translation
units. That public header pulls in complete BPF, IPv6 and networking type
definitions that its pointer-based API does not require. These additional
definitions can change the transitive type graph used by `genksyms` for existing
kernel exports, even when their function signatures are unchanged.

On the tested ARM64 Android 6.6 kernel, integrating VPNHide changed 54 existing
symbol CRCs. Six of those changes conflicted with imports from four collected
vendor/system modules. A controlled three-way experiment isolated the changes
to VPNHide's header dependencies.

## Change

- Keep `linux/types.h` and `linux/version.h` in the public header, and use
  forward declarations for pointer-only struct/union parameters.
- Include the real `linux/sockptr.h` on kernels >= 5.9 because `sockptr_t` is
  passed by value. Keep the existing pre-5.9 compatibility macros.
- Make those compatibility macros available before the `CONFIG_VPNHIDE`
  conditional, so the existing disabled stubs can use `VPNHIDE_SOCKPTR_T` too.
- Include `linux/ipv6.h` explicitly in the private backend header, preserving
  the backend's full type dependencies without exposing them to every hooked
  kernel translation unit.

The diff preserves all public function declarations, hook constants, and
existing disabled stub bodies at the current base. It leaves `apply.sh`'s
source-based detection of `VPNHIDE_SOCK_FROM_FILE_ONE_ARG` and
`VPNHIDE_FIB_RULE_HAS_UID_RANGE` intact. There are no hook-body changes, CRC
overrides, synthetic type definitions, or new `__GENKSYMS__` exceptions.

## Validation on this exact upstream base

Base: `bc55448046fd120c25ab110697deccec74681eaa`.

The current-base experiment completed successfully in
[GitHub Actions run 46201481825](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825),
using ARM64 `android15-6.6`, kernel
`palazik/android_kernel_common_oneplus_sm8750@7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`
(6.6.144), AOSP `clang-r563880c`, AutoFDO + ThinLTO,
`CONFIG_VPNHIDE=y`, `CONFIG_MODVERSIONS=y`, and `CONFIG_BPF_STREAM_PARSER=n`.

Three object builds used copies of one prepared source tree and the same
resolved configuration: pre-injection source control, unmodified current
VPNHide, and current VPNHide with the two header changes. The source control
retains `CONFIG_VPNHIDE=y`; it is an object-comparison control, not a separately
boot-tested kernel. All 20 kernel translation units touched by the current
injector and all four backend translation units are covered.

| Check | Result |
|---|---|
| Original current integration changes existing kernel CRCs | 54 changes |
| Candidate restores baseline target exports | All 343 match; zero removals |
| Baseline/candidate type tables in the 19 exporting kernel TUs | All identical |
| Remaining export-free kernel TU | Compiles and is included in coverage |
| Original/candidate backend type tables | All four identical |
| Current VPNHide export CRCs | All 31 preserved within this revision |
| Required backend export identities and defining objects | Exact match |
| Standalone public-header compile, VPNHide enabled and disabled | Both pass |
| Object-comparison gates | All 16 pass |
| Full linked `Image` | Build succeeds |
| Object CRCs checked against linked exports | All 374 match |
| Full linked export count | 17,447 |
| All 17,416 non-VPNHide export records vs the prior verified baseline | Identical |
| Configuration vs the prior D2/candidate build | Byte-identical |
| Captured vendor/system module imports | All 34,353 match in 593 modules |

The earlier 54 historical CRC pairs also reproduced exactly as an observation.
They were not used as the acceptance contract for this newer injector: the
current contract independently requires complete coverage, baseline CRC/type
table restoration, and preservation of the exact 31 current backend exports.

The built public candidate, after removing only the two feature-detection
lines inserted by `apply.sh`, matches this PR's canonical header byte for byte.
The built private candidate matches without normalization. The diff preserves
all 33 enabled function declarations, all hook constants and existing disabled
stub bodies. Patch application and reverse-application checks pass.

The 31-export preservation claim is **within the pinned current revision**.
Between the earlier backend and current upstream, eight exports were added
and 17 existing VPNHide export CRCs changed; those cross-revision differences
are not introduced by this two-header patch. No captured module in the audit
imports those changed VPNHide-owned exports.

## Earlier experiment and why the private include matters

The same approach was first validated on VPNHide 2.5.9 at
`1d68113b8cf48b0f9252332921c3245bcb75ca8c` in
[run 46195224053](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46195224053).
That injector touched 18 kernel TUs and added 23 backend exports.

The initial public-header-only candidate restored existing kernel CRCs but
changed four backend CRCs. The type dumps traced this to loss of the complete
`ipv6_devconf` dependency. Including `linux/ipv6.h` explicitly in the private
header restored those four backend CRCs without exposing that dependency to
all hooked kernel files.

[Detailed earlier method and type-reference paths](https://github.com/rolling-beans/actions_oplus_sm8750/blob/a6db50a7feeb7e47057bd916d7de9c022a0ebb6a/docs/KMI_VPNHIDE.md)

## Evidence and limits

- [Current run](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825)
- [Current machine-readable evidence](https://github.com/rolling-beans/actions_oplus_sm8750/tree/research/vpnhide-upstream-pr-20261129/kmi/vpnhide-20261129/upstream-current)
- [Current method and results](https://github.com/rolling-beans/actions_oplus_sm8750/blob/research/vpnhide-upstream-pr-20261129/docs/VPNHIDE_CURRENT_KMI_RESULTS.md)
- Evidence artifact `15286650728`, ZIP SHA256
  `deb3d72df440d6884d6da9475d406d816177b46a9661eed87ce8813acf226a79`.

The module audit is an offline check of the supplied collection. First-stage,
`vendor_boot` and `odm` coverage remains unverified, so zero captured import
conflicts is not a claim of complete firmware coverage or successful runtime
module loading. The underlying source preparation contains other kernel
patches; the paired experiment isolates the header change by using copies of
one prepared tree.

Other supported kernel profiles, including pre-5.9 compatibility branches,
have not received the same compile/KMI run. No device boot or runtime VPNHide
behavior test has been performed for this current-base candidate. This PR
makes no claim about the separate NoMount filesystem-hiding bootloop.
