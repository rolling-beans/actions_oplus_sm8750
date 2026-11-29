# LZ4: exact CRC reproduction and state-layout changes

Date: 2026-11-29. Analysis only; no kernel patch, CI run, or phone operation.

## Result

All ten LZ4 CRC differences are now reproduced from the library headers with the
exact `genksyms` sources from pinned Palazik commit
`7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`:

- Old header: **10/10 CRCs match the source STG**.
- New headers from the LZ4 1.10.0 patch: **10/10 CRCs match the current linked kernel**.
- A diagnostic third input with only `LZ4LIB_VISIBILITY` made empty restores five
  CRCs. The other five still differ because their stream-state type graphs changed.
- The saved BTF of the working D kernel independently confirms actual state-layout
  changes, including a larger HC state and reordered streaming-decode fields.
- None of these ten exports has an importer in the captured collection of 593
  vendor/system_dlkm modules. That collection has 34,353 total required imports;
  first-stage vendor_boot and odm coverage remains unavailable.

This group cannot be treated uniformly as harmless compiler attributes. In
particular, restoring all ten STG CRCs by hiding new stream definitions from
`genksyms` would conceal real differences in the state contract.

## Pinned source and method

The patch is
[`mrcxlinux/kernel_patches@18894b5647b6146b0101401190fa3c4abf7114a1:zram/001-lz4.patch`](https://github.com/mrcxlinux/kernel_patches/blob/18894b5647b6146b0101401190fa3c4abf7114a1/zram/001-lz4.patch),
Git blob `fd410a05b66082cf4439687a80f932ca0f3be325`.
Its complete removed `include/linux/lz4.h` was reconstructed and its Git blob
verified equal to the pinned
[`include/linux/lz4.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/include/linux/lz4.h):
`b16e15b9587a110fdce82b2271ef4b9097644357`.
The added `lib/lz4/lz4.h` and `lib/lz4/lz4hc.h` were reconstructed from the complete
patch hunks. The new public kernel header becomes a wrapper around those files.

`generate_probe_inputs.py` preserves those header declarations and substitutes only
their external include dependencies with the relevant Linux scalar typedef chains.
The chains were checked against the pinned `include/linux/types.h`,
`include/asm-generic/int-ll64.h`, and `include/uapi/asm-generic/int-ll64.h`, as well as
the saved BTF. Exact token spelling is retained: for example, `__signed__` and
`signed` have the same C meaning but produce different genksyms token streams.

Host GCC performs preprocessing only. The pinned genksyms executable then reads the
preprocessed declarations and explicit export markers, saving CRCs, complete
expanded declarations, and `.symtypes`. No kernel object or target machine code is
built by this probe. Exact reproduction of both observed ten-symbol CRC sets is the
acceptance check for the isolated declarations. The tool's SHA256 is
`5b774a54e6751b3f2ee57a61ab87490321082b5090441df60d4987af90633dfa`.

The three probe inputs are `before`, `after`, and `after_visibility_empty`. The last
is an analysis input only. It is not a proposed shipping kernel modification.

## Five CRCs explained solely by the visibility attribute

The new headers define `LZ4LIB_VISIBILITY` as
`__attribute__((visibility("default")))`; `LZ4LIB_API` uses that definition. The
old kernel header has no corresponding declaration attribute. For these functions,
all the CRC difference is reproduced by adding that token prefix:

| Export | STG / old probe | Current / new probe | New probe with visibility empty |
|---|---|---|---|
| `LZ4_compress_HC` | `0xddf86133` | `0x927798f2` | `0xddf86133` |
| `LZ4_compress_default` | `0x4f4d78c5` | `0x1f46eb66` | `0x4f4d78c5` |
| `LZ4_compress_fast` | `0x6004858d` | `0x768466b5` | `0x6004858d` |
| `LZ4_decompress_safe` | `0xc7c1107a` | `0xcaacb0bf` | `0xc7c1107a` |
| `LZ4_decompress_safe_partial` | `0x15bed7a5` | `0x3daaefd8` | `0x15bed7a5` |

Their declared parameter types and return types remain the same. Parameter name
changes do not enter these genksyms CRCs. The result is also independently
reproduced by standard CRC32 over the expanded token sequences printed with
`genksyms -D`, following the pinned
[`scripts/genksyms/genksyms.c`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/scripts/genksyms/genksyms.c).

**An attribute-only CRC cause does not prove identical runtime contracts.**
`LZ4_compress_HC` takes `void *wrkmem`, so its function CRC cannot describe the size
the caller must allocate. `LZ4HC_MEM_COMPRESS` changes from 262,192 to 262,200 bytes.
The new initialization code and stream representation must be considered when
assessing an old binary caller even though this function's CRC difference comes
only from visibility. This analysis does not claim a demonstrated overflow:
the new internal struct is 262,192 bytes, while the public union's minimum size is
262,200 bytes. The allocation contract changed; the exact writes and operations of
a particular caller require a separate check.

## Five CRCs with changed stream-state type graphs

| Export | STG / old probe | Current / new probe | New probe with visibility empty |
|---|---|---|---|
| `LZ4_compress_HC_continue` | `0x38f7b6e0` | `0x817590ab` | `0x872a07c2` |
| `LZ4_decompress_safe_continue` | `0x8a47043d` | `0x475a734c` | `0x213d0910` |
| `LZ4_loadDict` | `0x749849d8` | `0xfb35b0d5` | `0x0fb99fb1` |
| `LZ4_loadDictHC` | `0x93ff008c` | `0xd2afc8f7` | `0xa76bd7ab` |
| `LZ4_setStreamDecode` | `0x3b321462` | `0xab7b3309` | `0x59f97402` |

The graph changes include named versus anonymous unions, new typedef layers,
different array declarations, new or reordered fields, and additional dictionary
state. Removing visibility leaves every one of these five CRCs different from STG.
The experiment isolates visibility from the remaining graph differences; it does
not assign a separate numerical CRC contribution to every individual field.

## Layout evidence: STG versus saved D BTF

These are byte sizes read from the source STG and the already-saved BTF, respectively.
No fresh capture from the phone was required.

| Type | STG | Saved D BTF | Material difference |
|---|---:|---:|---|
| `LZ4_stream_t` | 16,416 | 16,416 | Same allocation size; internal field order and meaning change |
| `LZ4_stream_t_internal` | 16,416 | 16,416 | Dictionary and offsets move; `dictCtx` and `tableType` replace older state |
| `LZ4_streamHC_t` | 262,192 | 262,200 | Public stream union grows by 8 bytes |
| `LZ4HC_CCtx_internal` | 262,184 | 262,192 | New `dictCtx`; compression level narrows with two new flags |
| `LZ4_streamDecode_t` | 32 | 32 | Same size, different internal layout |
| `LZ4_streamDecode_t_internal` | 32 | 32 | `prefixEnd` and `extDictSize` exchange positions |

For normal stream state, `currentOffset` moves from byte 16,384 to 16,400 and
`dictionary` from 16,392 to 16,384. The old `initCheck` and `bufferStart` disappear;
the new layout has `dictCtx` and `tableType`. `dictSize` remains at byte 16,408.

For stream decode, the old order is `externalDict` at 0, `extDictSize` at 8,
`prefixEnd` at 16, and `prefixSize` at 24. The new order is `externalDict` at 0,
`prefixEnd` at 8, `extDictSize` at 16, and `prefixSize` at 24. Equal total size
therefore does not establish layout compatibility.

For HC, `compressionLevel` remains at byte 262,180, but changes from an unsigned
32-bit integer to a 16-bit `short`, followed by two one-byte flags. A dictionary
context pointer appears at byte 262,184. The source also renames `base` and
`dictBase` to `prefixStart` and `dictStart`, with updated implementation semantics.

Full member lists, offsets, and evidence hashes are in `causal-analysis.json`;
`live-btf-types.json` contains the relevant BTF type closure. The saved BTF SHA256
is `87353723e90b97cbcc77d33808cafbe5abb7fe09b2fc05382619c712bf93b4ab`.

## Integration consequence and limits

Keep the actual LZ4 type contract visible to genksyms. No blanket CRC normalization
is justified. The five visibility-only CRC differences can be classified separately
for analysis, but any future interoperability patch must also check caller workspace
contracts and the target module set.

The ten affected symbols have zero observed imports in the captured module set
(`module-imports.json`). This explains why these mismatches alone do not create a
known module-version rejection in that collection. It does not prove universal
compatibility with stock GKI modules or firmware partitions outside the capture.

The implementation update is part of the current kernel, and built-in callers
compiled together with the updated headers use those declarations. This analysis
does not establish correctness or performance of the LZ4 algorithm update, every
built-in caller's behavior, or compatibility of compressed data formats. It proves
the CRC mechanisms above and identifies concrete structural contract changes.
