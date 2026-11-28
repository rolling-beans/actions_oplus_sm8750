# Pinned current-main CI method

The pipeline is on `research/vpnhide-upstream-pr-20261129`, based on
`a6db50a7feeb7e47057bd916d7de9c022a0ebb6a`. The first current-profile run
[46201481825](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825)
completed successfully at project commit
`4e0c7f2807d25bc6682e082e1fce21507242021b`. Full results are recorded in
`docs/VPNHIDE_CURRENT_KMI_RESULTS.md`.

## Scope change established from upstream source

Backend `bc55448046fd120c25ab110697deccec74681eaa` has 31 exports in its four
backend C files for the 6.6 profile: core 1, filesystem 2, netlink 9, socket 19.
It adds eight exports relative to the previous 23-export backend.

The modern injector now touches 20 kernel translation units. New relative to
the previous probe are `net/ipv4/route.c` and `net/core/sock.c`. Its new
`adjust_filter()` can also add an explicit `net/nexthop.h` include to
`net/ipv4/fib_semantics.c` / `net/ipv4/fib_trie.c`, depending on kernel source.
`kmi/vpnhide-20261129/upstream-draft/source-contract.json` records the complete
20-TU and 31-export inventories.

## Minimal integration

The workflow changes only the backend pin, both probe command names/profile,
and the artifact labels. All compilation/configuration settings remain as in
the preceding experiment. The full linked Image still starts only after all
object gates pass.

The existing legacy comparator, legacy probe, expected historical CRC map,
and linked-image checker stay unchanged. The current comparator imports the
legacy parsers and graph analysis, then applies a separate explicit contract
selected with `--profile current-main-bc554480`.

The new public-header template is byte-identical to the current upstream PR
candidate. The probe preserves `apply.sh`'s detected macros and adds the same
private `linux/ipv6.h` include as the PR.

## Current acceptance contract

- Require all 20 kernel objects in each variant and all four backend objects in
  the original/candidate variants; unexpected evidence objects also fail.
- Require nonempty exports for all 19 exporting kernel objects. `net-procfs`
  remains the known export-free translation unit.
- Preserve the existing identical-config, VPNHide, MODVERSIONS, parser-off,
  baseline-export restoration, common export-set, and own-export CRC gates.
- Require the exact 31 backend export names in their source-verified objects,
  not merely an equal count between two incomplete builds.
- Require complete baseline/candidate kernel type-table equality and complete
  original/candidate backend type-table equality.
- Require the pinned backend SHA, kernel SHA, and explicit profile metadata.

The old global 54-symbol drift expectation is explicitly `NOT_APPLICABLE` to
this new injector. Its diagnostics remain in the report, but never determine
current acceptance. The legacy workflow's original 54-symbol gates are not
modified. The old count of 233 baseline exports was an observed result, not an
existing count gate, and cannot describe the expanded 20-TU scope.

If new injector dependencies, including `net/nexthop.h`, leave any residual
kernel CRC or type-table change after the header patch, the current gate
fails and keeps the evidence. Expected CRCs are not generated from the
candidate to make the run pass.

## Local validation

Twelve acceptance-boundary tests passed: a complete independent current
fixture; lost kernel export; residual kernel CRC; changed kernel type table
with equal CRCs; changed backend type table with equal CRCs; missing own export
in both variants; wrong own export name with the same count; changed own CRC;
omitted new TU in all variants; configuration drift; incorrect source pin;
unknown profile.

The source inventories were matched against the pinned injector and four
backend files. Candidate-header byte equality, Bash syntax, and workflow YAML
parsing also passed. The current-main kernel compile subsequently passed all
16 object gates, both standalone header builds and the linked-image checker.
No device boot/runtime test has been performed for this current-base candidate.
