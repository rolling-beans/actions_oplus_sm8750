# ICC A/B artifact review — 2026-11-29

The experiment establishes that the `__counted_by(num_nodes)` annotation in the genksyms representation of `struct icc_path` causes the seven previously identified CRC differences against the checked STG. It does **not** establish that changing those CRCs is appropriate for the phone's existing modules.

## Provenance

- [Actions run 46272036894](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46272036894), completed successfully, object-only experiment.
- [Workflow at the tested commit](https://github.com/rolling-beans/actions_oplus_sm8750/blob/6ac467e8305986c407cf5b9fbe9e70fb72101bcb/.github/workflows/Build%20Kernel%20AOSP.yml), blob `f61483a8f4af7bd8f753e90e572898fa6e490241`.
- Workflow commit: `6ac467e8305986c407cf5b9fbe9e70fb72101bcb`.
- Kernel revision: `7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`.
- Kernel source archive SHA-256: `1f810b2f389bf78400cced902f1a360f48922aed104d69b8f698cdef5696e5c6`.
- Evidence ZIP SHA-256: `fe7a974b9932d0521883e0a4605c38973fb8eb4daed3dd826f2a1cb76867772e`.
- Compiler output: Android build `14054515`, based on `r563880c`, Clang `21.0.0`, llvm-project revision `5e96669f06077099aa41290cdb4c5e6fa0f59349`.

## Independently verified results

| Check | Result |
|---|---|
| Exports recorded for `drivers/interconnect/core.o` | 22 in both variants; same names |
| Exports also present in the archived STG | 17 |
| CRC differences against STG within that intersection | Control 7; variant 0 |
| All CRC changes caused by the variant | **9** |
| Unchanged object CRCs | 13 |
| Changed `.symtypes` records | Exactly one: `s#icc_path` |
| Difference in that record | Removal of the `__counted_by__(num_nodes)` attribute tokens only |
| Export type graphs reaching `s#icc_path` | Exactly the same nine exports whose CRCs change |
| Resolved/control/variant `.config` | Byte-identical |
| Original/control internal header | Byte-identical |
| Control CRCs versus the previously linked current-VPNHide candidate | All 22 match |

The shared configuration SHA-256 is `ca61c20ed142106393916045b3d09b88d5c86bb093015d77a2fcb1b3dac403cb`. It retains `CONFIG_CC_HAS_COUNTED_BY=y`, `CONFIG_MODVERSIONS=y`, Clang ThinLTO, and BTF. This is the parser-off experiment configuration without VPNHide; it is not the VPNHide candidate's full configuration.

The two additional affected exports are outside the archived STG:

| Symbol | Control | Variant |
|---|---|---|
| `icc_get_name` | `0x7029654e` | `0x36407823` |
| `of_icc_get_by_index` | `0x0a768c2b` | `0x1e435f9a` |

Therefore, “seven restored CRCs and no other export changes” would be incorrect. The workflow records both additional changes, but its success condition deliberately does not reject additional CRC changes: it checks the seven expected baseline/restoration pairs, identical configuration selections, and an unchanged set of export names. A green run means this diagnostic succeeded; it is not a strict production KMI acceptance gate.

## What is preserved, and what has not been measured

The variant changes only `drivers/interconnect/internal.h`, adding a conditional for `__GENKSYMS__`. Its normal compiler branch keeps the original flexible-array declaration with `__counted_by(num_nodes)`. Both variants compile `core.o` and generate `.symtypes` successfully from the same prepared source tree, using identical make arguments except for output-directory names. Build logs show the object-compilation and symbol-type-generation steps.

This supports the source-level conclusion that the intended ordinary compiler declaration remains unchanged. It does **not** measure byte-identical machine code, debug information, or linked ABI. The archive contains `.symver` records extracted from `.core.o.cmd`, but not the object files, complete command files, preprocessed source, or a linked Image. No on-device load or runtime test was performed. The compiler identifies itself consistently in `clang-version.txt` and the config, but its executable hash was not archived.

The source archive and header snapshot identify the kernel base. The workflow also applies additional source patches; the artifact does not provide a complete immutable manifest of every floating external patch dependency. This limits whole-tree reproduction, while the within-run A/B result remains strong because both passes use the same prepared tree and the observed type-table difference is restricted to one annotation.

## Reproducible verification

Run `python3 verify_icc_artifact.py` with the original extraction layout, or pass the directory containing `control.symver` as its first argument. The verifier recomputes export counts and CRC changes, parses the STG independently, compares configuration bytes and every symbol-type declaration, checks that the changed type graphs exactly correspond to the changed exports, and writes `artifact-verification.json` with input hashes. When the previous linked candidate is present locally, it also checks all 22 control CRCs against that table.

The separate consumer audit is required before accepting any proposed CRC change. Existing phone modules expecting the control CRCs would lose version agreement under this variant, even though its STG match is improved.
