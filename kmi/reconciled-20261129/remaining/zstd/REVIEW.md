# ZSTD: complete context visibility explains all five source-STG CRC differences

Date: 2026-11-29. Offline causal analysis; no exported CRC, kernel source, or device setting was changed.

## Finding

The ZSTD update adds `compress/zstd_compress_internal.h` to `lib/zstd/zstd_compress_module.c`. That makes the full private `struct ZSTD_CCtx_s` visible in the translation unit exporting the existing kernel wrapper API. Its transitive definition becomes part of genksyms' input.

The actual object was compiled in [run 46277610731](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46277610731), at workflow revision `44babbb517a273148648755e5e8f523fdb53c5c7`. The downloaded ZIP matches SHA-256 `163fe1475ebec90669a8f4350cc3d50f956ae5a70ded086da4173a3ce8946350`. The complete captured type table reproduces all **25** ZSTD object-export CRCs with the original pinned genksyms CRC engine. All 25 also match the independently linked current-VPNHide candidate.

For the causal comparison, the analysis changes exactly one record in a temporary copy of the captured `.symtypes`:

```text
s#ZSTD_CCtx_s struct ZSTD_CCtx_s { UNKNOWN }
```

Every other type record remains unchanged. This restores all **five** differing STG values exactly:

| Symbol | Current object and full-graph replay | Opaque-context replay and STG |
|---|---|---|
| `zstd_compress_cctx` | `0xc752ed9d` | `0xf2628676` |
| `zstd_compress_using_cdict` | `0xe3ae8a15` | `0xe210316b` |
| `zstd_create_cctx_advanced` | `0xef7ca9a8` | `0x556d59f5` |
| `zstd_free_cctx` | `0x892eee26` | `0xeafdafcc` |
| `zstd_init_cctx` | `0x477f25a4` | `0x0a84b15d` |

There are 11 exports shared by this object and the archived STG. The other six continue to match. Thus the reference differences in this group are fully accounted for by visibility of the private context graph.

## The complete effect is larger than the five STG entries

The same diagnostic record change affects **13 of 25** exports, with 12 unchanged. Eight affected exports are absent from this STG:

- `zstd_cctx_set_param`
- `zstd_compress_sequences_and_literals`
- `zstd_compress_stream`
- `zstd_end_stream`
- `zstd_flush_stream`
- `zstd_init_cstream`
- `zstd_register_sequence_producer`
- `zstd_reset_cstream`

All 13 have **zero captured imports** in the existing collection of 593 vendor/system_dlkm modules and 34,353 import records. This is recorded in `module-imports.json`. It is not proof that no first-stage, vendor_boot, odm, external or future consumer exists.

## Source evidence and why simply deleting the include is not a fix

The relevant update is [mrcxlinux/kernel_patches at 18894b5, zram/002-zstd.patch](https://github.com/mrcxlinux/kernel_patches/blob/18894b5647b6146b0101401190fa3c4abf7114a1/zram/002-zstd.patch), Git blob `4ccd81176c1f1a463481d975cc1e6f9d31769fc7`. The original wrapper at [Palazik 7c4d3772](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/lib/zstd/zstd_compress_module.c) lacks the private include; the new compiled source snapshot contains it.

The updated wrapper also adds functions that instantiate `ZSTD_CCtx_params` on the stack to determine workspace bounds for external sequence producers. Those helpers need a complete internal parameter type. Removing the include without restructuring these dependencies would not be a justified implementation change. A future API-boundary cleanup could separate helpers needing private definitions from the established opaque-context exports, but that would require its own full export and consumer audit.

This analysis does not insert a `__GENKSYMS__` condition into the kernel or modify `Module.symvers`. The altered type table is solely an offline causal input.

## Real internal layouts changed too

The source-STG layout and the previously saved runtime D BTF show:

| Private type | STG size | Saved D size | Members, STG to D |
|---|---:|---:|---:|
| `ZSTD_CCtx_s` | 5,056 bytes | 5,264 bytes | 45 to 49 |
| `ZSTD_CCtx_params_s` | 176 bytes | 224 bytes | 23 to 30 |

The parameter structure adds external sequence producer fields and further compression controls. The context changes workspace fields and adds external sequence storage. The full member comparison is in `layout-comparison.json`; the BTF was already saved during earlier D research, not newly captured from the phone.

These internal changes are compatible in principle with a public API that treats the context as opaque and obtains workspace sizes through the matching library. They are not a proof of compatibility for a binary consumer that embeds a private struct, assumes a fixed workspace size, or combines old allocation assumptions with a new implementation. The fact that opacity restores an old function CRC must not be used to conceal such a consumer mismatch.

STG/DWARF layouts and genksyms token graphs are distinct representations. The STG can contain a complete debug type even when the exported function's historical genksyms CRC was calculated with that type opaque. The exact CRC replay, not the STG layout alone, establishes the cause here.

## Reproduction and limits

`full-causal-replay.json` records all 25 before/after CRCs, the single changed record, exact genksyms source and harness hashes, the host compilation command, and successful checks against the original object's `.cmd`. `causal-analysis.json` summarizes the STG intersection and all 13 changed exports.

`replay_genksyms.c` imports already parsed records through the pinned genksyms `read_reference()`, marks them as declared, and invokes the original `export_symbol()`/`expand_and_crc_sym()` implementation. The C parser is unused because `.symtypes` is already parsed. The CRC algorithm itself is unchanged. `replay_symtypes.py` creates the temporary variant and checks its baseline against measured CRCs.

The replay is not a compiled variant object and is not a linked or booted kernel. The original new CI is an object-only evidence collection using the unchanged prepared kernel. Together they establish the CRC mechanism, while runtime semantics, performance, and general interoperability of the compression-library update remain separate questions.
