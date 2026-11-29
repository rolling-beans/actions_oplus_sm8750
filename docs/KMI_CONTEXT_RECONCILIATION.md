# Kernel research: reconciliation of the parallel conversations

Date: 2026-11-29 (Europe/Moscow).

## Decisions supported by the combined evidence

1. Keep the verified VPNHide header-dependency fix and its prepared upstream PR draft. The full current-backend build restored the 54 non-VPNHide CRCs and introduced no new mismatch in the captured 593-module collection.
2. Keep the existing ICC exported CRCs for this phone. The successful counted-by experiment identifies a cause, but its variant would introduce 72 import-version mismatches across 27 captured modules, including 18 marked boot requested. Matching a source STG alone is not an integration criterion.
3. Correct the compiler comparison: both our AOSP workflow and Palazik's AOSP workflow select r563880c (Clang 21.0.0). r510928 (Clang 18.0.0) is a source-tree build.config.constants setting; it does not control these workflows' explicit PATH and CC selection. Palazik's separate COS/OOS workflow selects ZyCromerZ 19.0.0git. The exact compiler of an unspecified released Image or historical STG is not attested by these settings.
4. The NoMount failure is historical and occurred in association with reboot. The user explicitly reports no subsequent experiment. The exact shutdown/startup stage and historical NoMount binary remain unestablished; a new failure must not be inferred from this clarification.

## ICC experiment and its actual scope

[Run 46272036894](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46272036894) completed successfully at workflow revision `6ac467e8305986c407cf5b9fbe9e70fb72101bcb`. The downloaded evidence ZIP matches SHA-256 `fe7a974b9932d0521883e0a4605c38973fb8eb4daed3dd826f2a1cb76867772e`.

- 22 exports were measured for interconnect/core.o; 17 are represented in the archived STG.
- All seven known STG differences are reproduced in the control and disappear in the variant.
- Nine exports change in total: the seven plus icc_get_name and of_icc_get_by_index, which are outside this STG.
- Exactly one symtypes record changes, the counted_by attribute in icc_path. Exactly those nine export graphs reach that type.
- All 22 control CRCs agree with the previously linked current-VPNHide candidate.
- Configurations are byte-identical. The normal compiler branch retains counted_by, but object or machine-code identity was not measured by the original archive.

The original CI gate intentionally allows additional recorded CRC changes. Its green status proves the diagnostic result, not compatibility of the variant with existing modules. A full counterfactual import audit overlays all nine measured deltas on the linked current candidate and changes 34,353 matching imports into 34,281 matches plus 72 mismatches. The two additional exports have no captured consumers. No experimental Image was produced or loaded.

## Compiler provenance correction

The AOSP compiler choice originates in [Palazik commit 88d747f](https://github.com/palazik/actions_oplus_sm8750/commit/88d747fc2539c19120dbcf92f45c5402acb03dd1), titled "feat: add AOSP clang for AOSP roms", dated 2026-06-30. The [Palazik AOSP workflow at b489422](https://github.com/palazik/actions_oplus_sm8750/blob/b48942287fc4408d4d7c66b78ba8d1c1746ae9f7/.github/workflows/Build%20Kernel%20AOSP.yml) downloads the same r563880c toolchain as our workflow and invokes direct Kbuild with that toolchain first in PATH.

The checked ICC build reports Android compiler build 14054515, Clang 21.0.0, LLVM revision `5e96669f06077099aa41290cdb4c5e6fa0f59349`. The older source default remains useful provenance, but it is not evidence that our AOSP compiler differs from Palazik's AOSP compiler. Imported vendor-module CRCs also do not identify the compiler used for those modules: modpost can copy the provider's CRCs from Module.symvers.

## Continuing the remaining source-STG investigation

The linked current candidate still has 24 differences against the Palazik source STG: ICC 7, LZ4 10, ZSTD 5, BORE sysctl 1, LRNG 1. Explained differences are not automatically candidates for changing a working provider contract.

- BORE: exact pinned-genksyms probes reproduce both observed CRCs. The uint typedef and prefix read_mostly section attribute both contribute. The represented scalar remains unsigned int; scheduling behavior itself changes separately.
- LZ4: source/header probes and the saved runtime BTF distinguish visibility-attribute differences from real streaming-state layout changes. Details are recorded in the accompanying analysis.
- ZSTD and LRNG: a targeted object-only collection is prepared to capture their actual symtypes, full command files, object files, source snapshots, compiler hash, and patch dependency revisions. It does not introduce genksyms filters or modify exported CRCs. The six target control CRCs must match the already linked candidate.

The object collector is a separate research workflow; it does not build Image, package a flashing ZIP, publish a release, or touch the phone. Its results will be added after execution and inspection.

## Existing work retained

The VPNHide draft is at `docs/VPNHIDE_KMI_UPSTREAM_PR.md`, with patch `patches/vpnhide-kmi-upstream-bc554480.patch`. Its completed current-backend results are at `docs/VPNHIDE_CURRENT_KMI_RESULTS.md` and [run 46201481825](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825). No upstream PR was published.

The NoMount report remains at `docs/VPNHIDE_NOMOUNT_INVESTIGATION.md`. The clarification above supersedes any suggestion that a new bootloop was reproduced. No causal attribution to NoMount issue #62, issue #132, the ICC experiment, or the 24 STG differences has been established for that historical incident.

## Evidence limits

The module audit covers 593 captured vendor/system_dlkm modules and 34,353 imports; first-stage vendor_boot/odm coverage remains unverified. CRC agreement is not proof of every nested layout, semantic compatibility, or runtime behavior. The source STG is a reference contract, not an attestation of the exact stock binary and every proprietary module used by this phone.
