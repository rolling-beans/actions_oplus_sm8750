# BORE: `sysctl_sched_base_slice` CRC — isolated reproduction

Both recorded CRCs are reproduced exactly by the pinned kernel's own `genksyms`. The BORE patch changes two parts of the declaration: it substitutes the `uint` typedef for `unsigned int`, and adds a prefix `__read_mostly` section attribute. **Both changes participate in the hash.** Neither one alone reproduces the current CRC.

| Declaration variation | CRC |
|---|---|
| `unsigned int` without a section attribute | `0xc8eb9e9e` — exact archived STG |
| `uint` only | `0x096dd91d` |
| Prefix `__read_mostly` with `unsigned int` | `0x9332f20d` |
| Prefix `__read_mostly` with `uint` | `0xb874bc16` — exact current kernel |

The expanded tokens printed by `genksyms -D` explain the difference:

```text
unsigned int sysctl_sched_base_slice

__attribute__ ( ( __section__ ( ".data..read_mostly" ) ) ) typedef unsigned int uint sysctl_sched_base_slice
```

The second line retains the typedef declaration and its name in the recursive hash expansion. It is therefore incorrect to assume that genksyms collapses every alias to a canonical C type spelling. The section attribute is also retained, and its position in the declaration affects the serialized token sequence. Supplementary suffix-attribute cases in `probe-results.json` confirm that behavior; they are not proposed kernel changes.

## Primary source evidence

- [BORE patch in the previously tested current-VPNHide source workflow](https://github.com/rolling-beans/actions_oplus_sm8750/blob/4e0c7f2807d25bc6682e082e1fce21507242021b/patches/bore.patch): the `kernel/sched/fair.c` definition becomes `__read_mostly uint sysctl_sched_base_slice`; the `kernel/sched/sched.h` declaration is changed consistently.
- [Pinned `include/linux/types.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/include/linux/types.h): `uint` is `typedef unsigned int uint`.
- [Pinned ARM64 `asm/cache.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/arch/arm64/include/asm/cache.h): `__read_mostly` expands to `__section(".data..read_mostly")`.
- [Pinned `compiler_attributes.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/include/linux/compiler_attributes.h): `__section(section)` expands to `__attribute__((__section__(section)))`.
- [Pinned `genksyms.c`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/scripts/genksyms/genksyms.c): `expand_and_crc_sym` hashes recursively expanded tokens with a space after every token; `export_symbol` uses the standard CRC32 initial/final complements.

`genksyms-build-manifest.json` records the immutable source commit, Git blob hashes of every source file used to build the tool, and the tool binary SHA-256. The executable was built in an isolated VPS working directory from these verified files. Flex/Bison were downloaded as official Ubuntu packages and extracted locally to that directory; no packages were installed. No kernel build, device action, or remote repository mutation was needed for this probe.

## ABI and behavior are different questions

`uint` and `unsigned int` have the same C type, so this substitution does not change the variable's width, signedness, or representation. `__read_mostly` requests a data section; it does not make the variable C `const` or immutable. These observations explain why a CRC can change without a corresponding scalar-type layout change.

The BORE patch does change scheduler behavior: the initial base-slice value and the rule that updates it differ from the unpatched scheduler. That functional change must not be erased from the analysis merely because the declaration's C type is unchanged. This probe isolates the source of the **CRC difference**; it does not claim identical scheduler behavior, a full scheduler ABI comparison, or deployment readiness.

This is a minimal parser/CRC experiment, not a compilation of `kernel/sched/fair.o`. The planned object-level evidence collection can confirm the exact declaration in the fully prepared build. The exact match to both observed endpoints, together with the pinned source definitions and the two-factor matrix, establishes a strong causal explanation for this one mismatch.

## Reproduction

```sh
python3 reproduce_bore_crc.py /absolute/path/to/pinned/genksyms --output bore-crc-replay
```

The script reads the six minimal inputs from `probe-inputs.json`, invokes `genksyms -w -D -T`, asserts every expected CRC, and saves the emitted type tables and expanded declarations. The recorded baseline run is in `probe-results.json`. No production source is rewritten by the script.
