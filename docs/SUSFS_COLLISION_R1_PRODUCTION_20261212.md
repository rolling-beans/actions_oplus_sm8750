# SUSFS kallsyms collision — production integration (2026-12-12)

## Scope

Promote the R1 source correction validated in commit 214adbafd5135ffe09c1bc88f3b8e2eb8f73ba9a and Actions run [48960854841](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/48960854841) to the normal build workflow for ReSukiSU with SUSFS enabled.

Keep the existing dynamic dependency resolver. Each run resolves and checks out the selected upstream references before the compatibility check; the helper does not pin the dependency commits or fall back to an older version. The configured kernel baseline, toolchain and other previously fixed dependencies are unchanged.

The compatibility helper first checks the actual resolved source and tests preservation of ordinary kallsyms names. If upstream already preserves the names, no source modification is needed. Otherwise the verified R1 correction is applied only to reviewed source identities. An unknown source state fails closed rather than attempting an unreviewed patch. The linked-kernel verification remains enabled.

## Validation

Local validation on 2026-12-12 used BakaSU ee6f4c6d95aceb355856382e933b796e32df47d1 and SUSFS d04eb3aea3afe4e56863b5e6d4cdc25eca935e3e from the existing resolver.

- Source and host verification passed.
- All seven modified source files matched the reviewed R1 result by hash.
- A deliberately changed source identity was rejected.
- Repeating the operation on the corrected source made no further modifications.
- Workflow comparison confirmed only the two new conditional steps.

The previous R1 build booted successfully. A fresh production build with newly resolved dependencies is still needed to validate compilation, linked-kernel checks, ABI and runtime behavior. The local checks are not a substitute for that build.

## Update (2026-12-13): upstream correction and local patch retirement

The stable SUSFS 6.6 branch incorporated the known name collision correction at
[d7351e7bafb92a4e4ada170c96311ddb7a9b1815](https://gitlab.com/simonpunk/susfs4ksu/-/commit/d7351e7bafb92a4e4ada170c96311ddb7a9b1815).
Actions run [49094623868](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/49094623868)
compiled that revision with BakaSU ee6f4c6d95aceb355856382e933b796e32df47d1.
The local R1 correction was skipped and the linked kallsyms test passed:
138274 entries, including g=2, g_watch=0 and get_user_arg_ptr=2, matching System.map
for the tested names. This does not establish completeness for all symbol names
or runtime behavior.

The historical source-rewriting compatibility helper is retired from production.
The replacement susfs_kallsyms_verify.py preserves the host-generator and
linked-vmlinux checks without modifying kernel sources. A regression fails the
build rather than triggering a local correction. The historical R1 implementation
remains available in Git history. Dynamic upstream resolution remains enabled.

The same successful run also validated the authenticated VPNHide release API
resolver in commit 3eee3c06384c677e2c6471d856c14c688d418397.
