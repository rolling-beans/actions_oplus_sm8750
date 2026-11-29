# Remaining KMI evidence: independent archive verification

**PASS** for [Actions run 46277610731](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46277610731), workflow commit `44babbb517a273148648755e5e8f523fdb53c5c7`.

The downloaded artifact SHA-256 agrees with GitHub's artifact metadata:

`163fe1475ebec90669a8f4350cc3d50f956ae5a70ded086da4173a3ce8946350`

The ZIP is 2,275,610 bytes, contains 144 files, and passes its internal CRC check. Both hidden `.cmd` files are actually present in the archive, not merely referenced in the workflow.

## Independently recomputed checks

| Check | Result |
|---|---|
| Required objects | Both present and nonempty |
| `.symtypes` and complete `.cmd` | Present and nonempty for both objects |
| Object format | LLVM bitcode, consistent with ThinLTO |
| Recorded compile flags | AArch64, `oryon-1`, ThinLTO, AutoFDO profile |
| ZSTD exports parsed from `.cmd` | 25 |
| LRNG exports parsed from `.cmd` | 7 |
| Duplicate exports | 0 |
| Required current CRCs | 6/6 match |
| Corresponding declarations in `.symtypes` | 32/32 present |
| CRCs versus current linked VPNHide candidate | 32/32 match, no missing symbols |
| Captured source hashes | 124/124 match; no unlisted source files |
| Archived genksyms binary hash | Matches its accompanying checksum |
| Captured genksyms source files versus pinned Git blobs | 5/5 match |

The linked reference is the full Image export table from run `46201481825`, SHA-256 `3d6e95d80de6611bd319a421425a04c78f4ae3f1b2c224401d4f8f8c9f2a3fe3`. All 32 comparisons were made independently from the archived `.cmd` records, rather than accepting `report.json`'s stated status.

The built and resolved configs are byte-identical and also match the prior ICC control config. SHA-256: `ca61c20ed142106393916045b3d09b88d5c86bb093015d77a2fcb1b3dac403cb`. The archived STG is identical to the prior ICC reference.

Archived genksyms binary SHA-256: `3494126ff0ba8cd57163362babe8a9ffc78ff2a528a3eb85efceae44035fdbee`. The five implementation files (`genksyms.c`, `genksyms.h`, `keywords.c`, `lex.l`, `parse.y`) match their immutable Git blobs at kernel revision `7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`.

## Scope

This verification checks archive integrity, file completeness, source hashes, extracted CRC records, and agreement with the previously linked kernel. A subsequent independent replay also reproduced all 32 CRCs directly from the captured `.symtypes`, using the pinned source's original genksyms expansion/hash engine. Details are recorded in `replay-validation.json`.

The Clang executable's SHA-256 is recorded by CI, but its executable is not archived, so that hash cannot be independently recomputed from this artifact. Likewise, source-archive and external dependency revision records identify the observed build inputs; the 124 captured source files are the part independently rehashed here.

These results cover two translation units. They do not constitute a full Image build, module-loading test, runtime test, or proof of compatibility with all firmware components. No kernel source transformations or device operations were performed during this verification.

Machine-readable results, all 32 exports, object hashes, and detailed provenance are in `verification.json`.

## Offline engine review and validation

The small `replay_genksyms.c` harness includes the unchanged pinned `genksyms.c`. It imports already parsed type records through `read_reference`, marks imported symbols declared so that `find_symbol` can locate them, and invokes the original `export_symbol`/`expand_and_crc_sym` functions. It does not reimplement CRC arithmetic or recursive expansion. The wrapper preserves non-target records, validates the requested symbol set, and requires agreement with captured real CRCs when `--expected-symvers` is supplied.

Independent runs of this tool reproduced 25/25 ZSTD records and 7/7 LRNG records. To validate the newly introduced replay method across a known declaration change, it also reproduced 22/22 ICC control records and 22/22 ICC variant records from the existing artifact. These were offline replays of existing evidence, not repeated kernel builds. All four checks had zero mismatches.

The captured-baseline check is essential: importing a final type table is not a general substitute for the compiler's temporal declaration visibility. For these four captured inputs, exact agreement with every real export CRC validates the imported graph representation used for subsequent local type-record comparisons. Any analytical replacement remains a token-graph experiment and does not establish a compilable or deployable kernel patch.
