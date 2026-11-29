# Clang provenance reconciliation

Checked: 2026-11-29. Read-only remote investigation; no build, device, or repository changes.

## Correction to the parallel conversation

The statement “our compiler is newer than Palazik's compiler” was not supported by the evidence cited there. The file `build.config.constants` describes a source-tree default; Palazik's AOSP build workflow explicitly selects the same `clang-r563880c` as our workflow.

| Context | Declared compiler |
| --- | --- |
| Palazik / OnePlusOSS kernel source build.config.constants | r510928, LLVM 18.0.0 |
| Palazik 6.6.144 AOSP workflow at b489422 | r563880c, LLVM 21.0.0 |
| Our AOSP workflow at 94d0e0e | r563880c, LLVM 21.0.0 |
| Palazik normal ColorOS/OxygenOS workflow at b489422 | ZyCromerZ 19.0.0git-20240723 |

The AOSP variant was introduced by Palazik in [88d747f](https://github.com/palazik/actions_oplus_sm8750/commit/88d747fc2539c19120dbcf92f45c5402acb03dd1), dated 2026-06-30, with title “feat: add AOSP clang for AOSP roms”. That initial workflow already selected r563880c. Our later workflow consolidation (2d839730, 2026-09-15) retained it. The choice predates the present ICC and VPNHide experiments.

The current workflow downloads the r563880c prebuilt from Android's android16-qpr2-release branch, prepends its bin directory to PATH, and invokes direct Kbuild make with CC="ccache clang" and LLVM=1. This selects the executable explicitly. The r510928 assignment inside the kernel's build.config.constants does not override this workflow's PATH/CC.

Palazik's [AOSP workflow](https://github.com/palazik/actions_oplus_sm8750/blob/b48942287fc4408d4d7c66b78ba8d1c1746ae9f7/.github/workflows/Build%20Kernel%20AOSP.yml) and [normal workflow](https://github.com/palazik/actions_oplus_sm8750/blob/b48942287fc4408d4d7c66b78ba8d1c1746ae9f7/.github/workflows/Build%20Kernel.yml) differ in their selected toolchains. The [README](https://github.com/palazik/actions_oplus_sm8750/blob/b48942287fc4408d4d7c66b78ba8d1c1746ae9f7/README.md) describes AOSP builds, including crDroid, separately from ColorOS/OxygenOS builds and says published Releases are the latter. Treat this as the project's documented build policy, not a claim that compiler version alone determines compatibility.

Our resolved build configuration and ICC's clang-version.txt independently identify Android build 14054515, clang 21.0.0, based on r563880c, LLVM revision 5e96669f06077099aa41290cdb4c5e6fa0f59349. Official AndroidVersion.txt agrees. Official r510928 AndroidVersion.txt reports 18.0.0.

The compiler used for a particular Palazik released Image and the compiler used when the historical STG was generated have not been attested from that Image/build's own provenance. Do not claim r510928 compiled either merely because it appears in source configuration.

Full URLs, blob IDs, workflow line evidence and limitations are recorded in clang-provenance.json. The ICC experiment—not the compiler comparison by itself—is the direct evidence about the counted_by effect on CRC.

