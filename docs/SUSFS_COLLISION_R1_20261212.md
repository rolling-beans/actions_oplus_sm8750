# SUSFS collision R1 (2026-12-12)

Isolated experiment derived from successful run 48035346729 and workflow commit 9e980b8e6d1f4df5289f8d80ad1904d558d14fcb.

Question: does the symbol-name correction in upstream SUSFS commit 05d29980a18ef703af89f7d309d853f65bca6541 restore unrelated kernel entries in a linked GKI 6.6.144 image?

Use the existing AOSP workflow on this research branch with all default inputs (ReSukiSU, SUSFS enabled, github_release false). Resolve the six dynamic inputs to the exact revisions from the reference run. No other dependency refresh is included. This is a local compatibility adaptation for the BakaSU variant, not a verbatim cherry-pick of the GKI 6.1 patch. The ordinary production ABI/configuration gates remain enabled. The source preparation checks exact SHA-256 identities and expected replacement counts; a local GCC test independently reproduced the collision and verified preservation of the ordinary test symbols before CI. The linked check reads the real ELF kallsyms data and compares affected names to System.map. The diagnostic artifact contains source and linked JSON evidence. No runtime or boot validation is implied by build success.

The main branch, upstream SUSFS and device are not changed. No GitHub Release is requested. This experiment addresses observed collisions only; it does not establish completeness of the internal table.
