# LRNG: the add_disk_randomness CRC cause is established

Checked 2026-11-29. **The classic `random.c` and LRNG objects reproduce both real CRCs under the same configuration. Transferring only their measured reachable type-graph differences reproduces the mismatch in both directions.** The cause is translation-unit-dependent visibility of nested types, with an unchanged direct function signature.

## The real object pair

[CI run 46279017015](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46279017015) compiled `drivers/char/random.o` and `drivers/char/lrng/lrng_interface_random_kernel.o` separately from one prepared source tree. It used the same LRNG-enabled configuration for both objects. No linked Image was produced and the duplicate function providers were never linked together.

| Measurement | Classic random.c | LRNG replacement |
| --- | --- | --- |
| `add_disk_randomness` CRC | **0x09626c97** | **0xf6e7347d** |
| STG comparison | Exact match | The observed mismatch |
| Export CRCs verified by offline replay | **13 / 13** | **7 / 7** |
| Complete captured type-table records | 732 | 568 |
| Records reachable from this export | **720** | **562** |

The two captured configurations are byte-identical, SHA-256 `ca61c20ed142106393916045b3d09b88d5c86bb093015d77a2fcb1b3dac403cb`. Thus this comparison changes the exporting translation unit while retaining the compiler, prepared source tree and configuration.

The exact direct signature in both graphs is:

```c
void add_disk_randomness(struct gendisk *disk);
```

Six of the seven shared export names also have identical CRCs in the two real objects. The sole differing shared export is `add_disk_randomness`.

## What changes in the reachable graph

There are **23 differing records shared by the two reachable graphs**: 22 structs and one enum. Every one has a complete definition in the classic translation unit and an opaque `UNKNOWN` definition in LRNG. There are no other changed definitions among records common to these two reachable graphs. The complete classic definitions lead to **158 further reachable dependencies**. LRNG has no reverse-only reachable records.

The full measured set is:

| Area | Records complete in classic and opaque in LRNG |
| --- | --- |
| Device / firmware descriptions | `dev_dma_attr`, `acpi_device_id`, `device_node`, `of_device_id` |
| Memory / block writeback | `backing_dev_info`, `bdi_writeback`, `mem_cgroup`, `readahead_control`, `reclaim_state`, `swap_info_struct`, `wait_page_queue`, `writeback_control` |
| Namespaces / cgroups | `cgroup_namespace`, `css_set`, `ucounts`, `user_namespace`, `uts_namespace` |
| Tracing / performance statistics | `perf_event`, `perf_event_context`, `taskstats`, `trace_eval_map`, `trace_event_call` |
| Sequential-file interface | `seq_file` |

For example, one short path is `add_disk_randomness -> gendisk -> backing_dev_info`. Another goes through `gendisk -> block_device_operations -> module -> trace_event_call`; definitions reached through tracing then expose more task, namespace and memory-management types. genksyms follows these pointer-linked declarations when generating the CRC; it does not stop at the function's immediate argument type.

The different include environments are visible in the source and captured dependencies. Classic `random.c` includes `utsname.h`; it also reaches memory-management declarations through `suspend.h` / `swap.h` and tracing declarations through `syscalls.h` / `trace/syscall.h`. The exact causal claim rests on the captured type graphs and their replay, rather than an assumed one-header explanation.

## Bidirectional causal replay

The offline harness imports captured `.symtypes` records using the original `read_reference` function, marks them declared, and calls the **unmodified `export_symbol` / `expand_and_crc_sym` code** from the pinned genksyms source. Before any diagnostic changes, all 13 classic and all 7 LRNG CRCs were reproduced exactly against the actual `.cmd` records.

| Diagnostic transformation | Replayed `add_disk_randomness` CRC | Result |
| --- | --- | --- |
| Actual LRNG graph, unchanged | **0xf6e7347d** | Actual LRNG reproduced |
| Restore the 23 classic definitions plus their 158 dependent records in the LRNG graph | **0x09626c97** | Actual classic and STG reproduced |
| Actual classic graph, unchanged | **0x09626c97** | Actual classic reproduced |
| Replace those same 23 classic records with their actual LRNG opaque forms | **0xf6e7347d** | Actual LRNG reproduced |

In each diagnostic direction, the entire reachable definition map also equals the target capture's reachable definition map. This is a sufficient, measured explanation of the CRC difference. **Individual necessity of each of the 23 records, and a minimum subset, were not investigated.** No arbitrary CRC-fitting tokens were introduced.

The observed results and hashes are in `pair-causal-replay.json`; full changed declarations and shortest dependency paths are in `pair-closure-comparison.json`. The two diagnostic tables are retained as `pair-lrng-restored-classic-graph.symtypes` and `pair-classic-with-lrng-opacity.symtypes`. `replay_lrng_pair.py` contains the reproducible two-capture procedure, using the sibling `replay_symtypes.py` and `replay_genksyms.c` helpers.

## Correction of the earlier timer hypothesis

The source-only hypothesis focused on `gendisk.random -> timer_rand_state`, because classic `random.c` contains a three-field definition and the LRNG source does not. The actual captures show:

```text
s#timer_rand_state struct timer_rand_state { UNKNOWN }
```

**This record is identical in both real CRC graphs. It is not among the 23 differing records and does not explain the observed pair.** The earlier one-record hypothesis is rejected. Its hypothetical replacement produced `0x45100154`, which already failed to match STG; the real pair now identifies the actual differences. A source definition's existence alone was insufficient evidence of its captured genksyms visibility.

## CRC cause and runtime behavior are separate

The API argument and return types remain unchanged, but the implementation behavior does change with LRNG. Classic `add_disk_randomness` checks `disk` and `disk->random`, then feeds disk-event timing to `add_timer_randomness`. The LRNG replacement is an **empty function**; its `rand_initialize_disk` is empty as well. This is a real change in the disk-event entropy collector. It does not by itself establish that the complete LRNG is weak, because LRNG uses its other configured entropy sources.

The source also changes `EXPORT_SYMBOL_GPL` to `EXPORT_SYMBOL`. This is an export-policy change. It does **not** cause the CRC difference: the exact `export.h` maps both forms to the same `__GENKSYMS_EXPORT_SYMBOL(sym)` marker for genksyms.

Restoring a classic CRC would not restore the old entropy-collection behavior. This report establishes the CRC cause; it does not approve a production CRC change or substitute for the separate audit of the phone's actual module imports.

## Provenance and scope

- Kernel source: `palazik/android_kernel_common_oneplus_sm8750@7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`.
- Classic source blob: `c66aecb56164058aa86ab5dd8a9464008763f955`, verified equal to the captured `random.c`.
- LRNG patch: [palazik/kernel_patches@060d753e](https://github.com/palazik/kernel_patches/blob/060d753ed9a088bfcc3f7408690eeaa591291d61/common/lrng/lrng_v60_android15-6.6.patch), blob `7567dc0cb49913840884291c6e7c9d6cc225841f`. The pair CI's dependency manifest records that exact repository revision.
- Pair workflow commit: `cc61f0db7207c499fa0283a88dd05354ee4b987a`.
- Artifact: `15316634215`; ZIP SHA-256 `2a8f2451eac1c0fbb1a06697b2f39fbf8c80316e8d3fb27c687a2e11f422f0b7`.
- Original genksyms source blob: `6b0eb3898e4ec7a8a3925aa400003e77c16ab45a`; the pair source equals the earlier captured source used to build the offline harness.

The harness was also independently checked against 76 captured export records across ICC control/variant and the initial ZSTD/LRNG objects before this pair. A final type-table replay is not universally interchangeable with temporal C declaration visibility; the required full baseline CRC match establishes its applicability to these captures.

No phone setting, loaded kernel, module loader or runtime RNG selection was changed by this investigation.
