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
- ZSTD and LRNG: the targeted object-only collection completed successfully in run 46277610731 at 44babbb517a273148648755e5e8f523fdb53c5c7. All 6 targeted CRCs and all 32 measured object exports match the already linked candidate. All 124 source snapshot hashes were checked. ZSTD replay of one private context record restores its 5 STG values exactly; all 25 original ZSTD CRCs are independently reproduced. The direct classic-random/LRNG pair in run 46279017015 at cc61f0db7207c499fa0283a88dd05354ee4b987a also completed: classic CRC exactly matches STG (09626c97), LRNG matches the linked candidate (f6e7347d). The two actual reachable graphs differ by 23 complete-to-opaque records plus 158 associated dependencies. Transferring the measured graph differences reproduces both CRCs in both directions. timer_rand_state is opaque in both real captures and was not a causal difference.

The object collector is a separate research workflow; it does not build Image, package a flashing ZIP, publish a release, or touch the phone. Its completed results and raw type evidence are retained with this reconciliation. The completed follow-up pair resolves the final LRNG difference. All 24 source-STG differences are now causally explained; none was normalized in a shipping kernel by this research.

## Existing work retained

The VPNHide draft is at `docs/VPNHIDE_KMI_UPSTREAM_PR.md`, with patch `patches/vpnhide-kmi-upstream-bc554480.patch`. Its completed current-backend results are at `docs/VPNHIDE_CURRENT_KMI_RESULTS.md` and [run 46201481825](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825). No upstream PR was published.

The NoMount report remains at `docs/VPNHIDE_NOMOUNT_INVESTIGATION.md`. The clarification above supersedes any suggestion that a new bootloop was reproduced. No causal attribution to NoMount issue #62, issue #132, the ICC experiment, or the 24 STG differences has been established for that historical incident.

## NoMount source selection discovered during reconciliation

The older ICC workflow downloads kernel/setup.sh from the dev branch but invokes it without a version argument. The setup script then selects the latest v* tag. This is why the unchanged ZSTD/LRNG evidence run records NoMount dcd77d03e9912f397a586d7da81694d1628f170e (v2.3.1), which is 11 commits behind dev 87b05967532a039f5d3bea660eadcabed43d3e71. The newer VPNHide research workflow already explicitly passed dev. This is a workflow-input difference, not an upstream rollback or a phone update.

The intervening commits include c803cbf0, the full-path native-parent pinning fix associated with shutdown/FUSE whiteouts. It is absent from the release used by the old diagnostic workflow and present in the previously observed dev revision. That issue used emulated-storage paths; VPNHide hides proc/sys interface paths. Neither the exact historical kernel-integrated NoMount revision nor a matching panic trace has been established for the user's old reboot incident. Preserve the explicit version choice when preparing a future full build; do not copy the older workflow wholesale as a production change.

## Evidence limits

The module audit covers 593 captured vendor/system_dlkm modules and 34,353 imports; first-stage vendor_boot/odm coverage remains unverified. CRC agreement is not proof of every nested layout, semantic compatibility, or runtime behavior. The source STG is a reference contract, not an attestation of the exact stock binary and every proprietary module used by this phone.
