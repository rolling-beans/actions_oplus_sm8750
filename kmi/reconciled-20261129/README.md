# Reconciled kernel evidence — 2026-11-29

The user-facing report is `docs/KMI_RESEARCH_RECONCILED_RU.md`. The 24 source-STG differences are explained, not normalized in a shipping kernel. `classification.json` maps each symbol to its cause and captured consumers.

## Immutable builds

| Evidence | Run | Workflow revision | Archive SHA-256 |
|---|---|---|---|
| ICC counted-by A/B | [46272036894](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46272036894) | `6ac467e8305986c407cf5b9fbe9e70fb72101bcb` | `fe7a974b9932d0521883e0a4605c38973fb8eb4daed3dd826f2a1cb76867772e` |
| Unchanged ZSTD/LRNG objects | [46277610731](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46277610731) | `44babbb517a273148648755e5e8f523fdb53c5c7` | `163fe1475ebec90669a8f4350cc3d50f956ae5a70ded086da4173a3ce8946350` |
| Classic random/LRNG pair | [46279017015](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46279017015) | `cc61f0db7207c499fa0283a88dd05354ee4b987a` | `2a8f2451eac1c0fbb1a06697b2f39fbf8c80316e8d3fb27c687a2e11f422f0b7` |

All use pinned kernel source `7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`. The full CI archives contain additional source snapshots, compiler/build logs and objects; selected non-private type evidence and reproducible analyses are retained here independent of artifact retention. Original recorded paths in JSON describe the extraction environment; the captures below have shorter repository paths.

## Structure

- `captures/icc/`: both measured symbol-type tables, CRC records, header variants and original report.
- `captures/zstd-lrng/`: original report and the two objects' `.symtypes`/`.cmd` records.
- `captures/lrng-pair/`: separate classic and LRNG type/CRC records, their real source files, and the exact genksyms C source required by the replay.
- `remaining/lz4/`: complete before/after header probes, CRCs, relevant BTF layouts, and consumer summary.
- `review/bore/`: exact typedef/section isolation and source/tool provenance.
- `remaining/zstd/`: complete-context causal replay, real layout changes and all 13 affected-export consumer counts.
- `remaining/lrng/`: two real graph comparison and bidirectional causal replay.
- `remaining/verification/`: independent archive, source-hash, linked-export and replay checks.
- `nomount-delta/`: why an unparameterized dev setup script selected an older release tag.

The canonical source STG remains available in the pinned kernel repository at `android/abi_gki_aarch64.stg`, SHA-256 `5f7b99b24404fa77676e0fe9c379ca5bb3b727c70a3bc2219c2857bc04628194`. It is already included in each full Actions archive. Raw private module manifests are not published; the public files contain only aggregate evidence.

## Reproduce ZSTD CRC causality

From the repository root, with Python 3 and a host C compiler:

```sh
python3 kmi/reconciled-20261129/remaining/replay_symtypes.py \
  --symtypes kmi/reconciled-20261129/captures/zstd-lrng/objects/lib/zstd/zstd_compress_module.symtypes \
  --genksyms-source kmi/reconciled-20261129/captures/lrng-pair/source/scripts/genksyms/genksyms.c \
  --expected-symvers kmi/reconciled-20261129/captures/zstd-lrng/objects/lib/zstd/.zstd_compress_module.o.cmd \
  --opaque 's#ZSTD_CCtx_s' \
  --out /tmp/zstd-causal-replay.json
```

This compiles a small host analysis harness, not a kernel. It first verifies all 25 measured baseline CRCs, then changes one record in a temporary type-table copy and reports all 13 affected exports, including the five in STG.

## Reproduce the LRNG pair

```sh
python3 kmi/reconciled-20261129/remaining/lrng/replay_lrng_pair.py \
  --pair-evidence kmi/reconciled-20261129/captures/lrng-pair \
  --out-dir /tmp/lrng-pair-replay
```

This verifies all 13 classic and 7 LRNG baseline CRCs, the identical direct declaration, the 23 measured complete/opaque differences and 158 additional dependencies, and both directions of the resulting CRC change. It does not infer that each changed record is individually necessary. It confirms that timer_rand_state is identical and opaque in both real captures.

The same generic replay tool can check the retained ICC and LZ4 `.symtypes` against their corresponding `.symver` files without any replacement argument. Do not interpret a diagnostic opaque-type replacement as an approved source or loader modification.

## Workflow caution

The branch's workflow is a diagnostic object collector. It is not a combined production kernel workflow. Its tested revisions preserve the old ICC experiment's NoMount setup invocation for provenance; that invocation selects v2.3.1 because it omits the version argument. The newer VPNHide research workflow explicitly selected dev. The source-selection report records this distinction so that a future full build does not accidentally inherit the older release.
