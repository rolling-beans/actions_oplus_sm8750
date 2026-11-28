# VPNHide current-main KMI validation

Date: 2026-11-29. Result: **PASS for the pinned Android 6.6 build and captured
module collection; runtime behavior and full firmware coverage remain unverified.**

## Source and run identity

| Item | Value |
|---|---|
| CI run | [46201481825](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46201481825) |
| CI project commit | `4e0c7f2807d25bc6682e082e1fce21507242021b` |
| VPNHide backend | `bc55448046fd120c25ab110697deccec74681eaa` |
| Kernel source | `7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b` |
| Profile | ARM64, android15-6.6, kernel 6.6.144 |
| Toolchain and optimization | AOSP clang-r563880c, AutoFDO + ThinLTO |
| KMI evidence artifact | `15286650728` |
| Artifact SHA256 | `deb3d72df440d6884d6da9475d406d816177b46a9661eed87ce8813acf226a79` |

The artifact was downloaded through the GitHub connector and its complete
ZIP digest verified before analysis. The two candidate headers were compared
against the canonical upstream patch. Public bytes match after removing only
the two source-detected feature defines recorded by the probe; private bytes
match without normalization. Enabled and disabled standalone header builds
both completed successfully. The artifact includes their compilation log,
not the resulting standalone ELF object files.

## Paired object experiment

The current injector affects 20 kernel C files, including the newly covered
`net/core/sock.c` and `net/ipv4/route.c`. Four backend C files define exactly
31 exports. The current comparator checks both names and defining objects.

All variants use copies of one prepared source tree and identical effective
configuration. The baseline restores pre-injection C files while retaining
`CONFIG_VPNHIDE=y`; it is a source-control object build, not a separate
boot-tested image.

| Observation | Result |
|---|---:|
| Baseline exports in the covered kernel objects | 343 |
| Original/current candidate exports in covered objects | 374 / 374 |
| Baseline to original: changed common CRCs | 54 |
| Baseline to candidate: changed common CRCs | 0 |
| Original to candidate: restored kernel CRCs | 54 |
| Added backend exports | 31 |
| Removed exports | 0 |
| Acceptance gates | 16 / 16 PASS |

Every exporting kernel TU has an identical full parsed `.symtypes` table in
baseline and candidate: 19 of 19. The export-free `net/core/net-procfs.c` also
compiles and is covered. All four backend type tables are identical between
original and candidate. All 31 backend CRCs are preserved within this base.

The historical global 54-symbol acceptance contract was deliberately retained
only for the earlier pinned experiment. The current profile independently
requires full object coverage, complete baseline restoration and exact
current backend-export preservation. After this run, comparison against the
old observations nevertheless found the same 54 names and exact CRC pairs.

## Linked image and full symbol table

The full Image was built only after every object gate passed. Its
`vmlinux.symvers` has 17,447 exports. All 374 object-probe export CRCs match
their linked values. The final `.config` is byte-identical to the probe and
the prior D2/verified candidate configuration.

| Output | SHA256 |
|---|---|
| Image | `258c1d6fcd6012a2a754f3f9f439eb48d93de2898d7b5e8c5bede0913c56d3ff` |
| vmlinux.symvers | `3d6e95d80de6611bd319a421425a04c78f4ae3f1b2c224401d4f8f8c9f2a3fe3` |
| .config | `574d8d03716bb63946ae177fc0c33f9ddb39f4a28dc95b570acdb282e8cd301f` |

All 17,416 non-VPNHide export records match the prior verified candidate from
run 46195224053, which had matched the no-VPNHide reference. Therefore the
earlier 24 source-STG differences are unchanged by this current VPNHide
candidate; this experiment does not resolve or reclassify them.

Across backend versions, eight VPNHide exports were added and 17 existing
VPNHide-owned CRCs changed. That does not contradict patch preservation:
original-current and patched-current have identical 31 backend CRCs. This
header patch does not promise backend API/KMI stability across upstream
versions.

## Captured-module import audit

The full current symbol table was also compared on the private analysis host
against the existing 593-module collection, with exact expected counts of
593 modules and 34,353 import instances. The public aggregate result contains
no module paths, application selections or firmware identifiers.

| Comparison to the original D build | Original D | Current candidate |
|---|---:|---:|
| Matched captured imports | 34,347 | 34,353 |
| CRC mismatches | 6 | 0 |
| Modules with definite CRC-based rejection | 4 | 0 |

The aggregate comparison reports 71 changed export CRCs relative to original
D: 54 restored ordinary-kernel CRCs plus 17 cross-revision VPNHide-owned CRC
changes. Only the six previously conflicting ordinary-kernel symbols have
consumers among the changed-export set in the captured collection. The
VPNHide-owned changes have no captured consumers.

The module audit status remains `PARTIAL_OR_UNVERIFIED` because first-stage,
vendor_boot and odm coverage is incomplete/unapproved. Zero captured CRC
conflicts does not prove structural ABI compatibility, boot safety or runtime
VPNHide behavior.

## Durable evidence in this research branch

`kmi/vpnhide-20261129/upstream-current/` contains:

- `object-report.json`: all acceptance gates, counts, CRC comparisons and
  hashes of the raw evidence inputs.
- `linked-report.json`: object-to-linked validation and output digests.
- `header-provenance.json`: actual candidate identities and detected defines.
- `export-comparison.json`: full-table comparison with the prior verified build.
- `module-imports.json`: aggregate private collection audit.

The draft PR body is `docs/VPNHIDE_KMI_UPSTREAM_PR.md`; its code diff is
`patches/vpnhide-kmi-upstream-bc554480.patch` (two headers). The separate
NoMount investigation is `docs/VPNHIDE_NOMOUNT_INVESTIGATION.md` and is not
claimed as solved by the KMI change.
