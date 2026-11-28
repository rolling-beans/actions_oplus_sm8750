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

## Completed experiment on the earlier backend revision

The following results apply to the same header fix on VPNHide Next 2.5.9,
commit `1d68113b8cf48b0f9252332921c3245bcb75ca8c`.

- Kernel: `palazik/android_kernel_common_oneplus_sm8750` at
  `7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b` (6.6.144).
- Profile: `android15-6.6`, ARM64, AOSP `clang-r563880c`, AutoFDO + ThinLTO.
- Configuration: `CONFIG_VPNHIDE=y`, `CONFIG_MODVERSIONS=y`,
  `CONFIG_BPF_STREAM_PARSER=n`.

The baseline, original VPNHide, and fixed VPNHide object builds used copies of
one prepared source tree and an identical resolved configuration. The baseline
restored pre-injection source files while retaining that configuration; it was
an object-comparison control, not a separately boot-tested kernel.

| Check | Result |
|---|---|
| Original header reproduces historical CRC changes | All 54 pairs match |
| Fixed header restores baseline exports in the object probe | All 233 match |
| Baseline/fixed `.symtypes` for exporting kernel translation units | All 17 identical |
| Original/fixed `.symtypes` for backend translation units | All four identical |
| Own VPNHide export CRCs | All 23 preserved |
| Standalone public-header compile, VPNHide enabled and disabled | Both pass |
| Full linked `Image` | Build succeeds |
| Full linked kernel compared with the no-VPNHide reference | All 17,416 common export records match; 23 VPNHide exports added |
| Collected-module CRC conflicts | Six before; zero after |

The private module collection contains 593 modules with 34,353 import
instances. This is an offline compatibility check for that collection, not a
claim of complete firmware coverage or successful runtime module loading.

The explicit private IPv6 include is necessary: the initial public-header-only
candidate restored the existing kernel CRCs but changed four VPNHide export
CRCs. Adding the private include restored all four and passed the new-export
preservation gate.

Evidence:

- [Successful CI run](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46195224053)
- [Detailed method, source pins, and measured type-reference paths](https://github.com/rolling-beans/actions_oplus_sm8750/blob/a6db50a7feeb7e47057bd916d7de9c022a0ebb6a/docs/KMI_VPNHIDE.md)
- [Machine-readable aggregate evidence](https://github.com/rolling-beans/actions_oplus_sm8750/tree/a6db50a7feeb7e47057bd916d7de9c022a0ebb6a/kmi/vpnhide-20261129)

## Current-base validation and remaining work

This draft is rebased to
`bc55448046fd120c25ab110697deccec74681eaa`, the inspected `main` head.
That revision adds networking APIs, so the earlier public-header template was
adapted rather than copied over it.

Completed for this exact draft:

- Patch application and reverse-application checks against the pinned base.
- Patched bytes match both supplied candidate headers.
- All 33 enabled function declarations, all hook constants, and the existing
  disabled stub bodies are unchanged.
- Every named struct/union API type has a common forward declaration; the
  `apply.sh` feature-detection insertion point is preserved.

Still pending for this exact base:

- Repeat the paired kernel compile and `genksyms` comparison.
- Check the supported legacy kernel profiles for formerly implicit include
  dependencies. Retaining version branches does not establish build coverage.

No device boot or runtime VPNHide test has been performed for this patch.
The measured 54-symbol result above is specific to the pinned earlier
backend/kernel/configuration; it is not claimed for every supported kernel or
for the current `main` before rerunning the experiment.
