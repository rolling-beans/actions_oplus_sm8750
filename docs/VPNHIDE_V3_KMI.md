# VPNHide 3.0.0 KMI experiment (2026-12-02)

Research branch only. Production master remains at 2.5.9 until the new gates pass.
Backend b8b73c31e686db7795fd430318ddc28369a75860 (version code 30000).
Kernel 7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b (6.6.144).
Header-only port of the previously verified fix: no hook logic changes.
Local patch apply/reverse and exact API/stub preservation passed; upstream 11
legacy and 21 network injector tests passed. Sparse source-only structural
application succeeded on the pinned kernel; 25 existing C translation units
are modified. 37 backend exports are source-verified.

The manual AOSP research workflow uses current master build inputs, fixes
kernel/backend source pins, and creates baseline/original/lean objects in the
same resolved configuration. It checks full .symtypes tables and CRCs,
source-inventory delta, exact backend export inventory and standalone headers.
Only successful object gates select the patched headers for full Image link.
The linked output must preserve tested object CRCs and match the fingerprint
of all 17,416 non-VPNHide exports (CRC and export metadata) in independently
downloaded run 46201481825, artifact 15286650728.

If the full export fingerprint differs, inspect the saved symbol tables and
build input provenance; do not lower the gates just to pass. Matching the
reference implies no new kernel-export CRC differences for the previously
checked module collection, but this is not a new scan of the 593 module
manifests. No device action, boot test or runtime module loading is implied.
This workflow deliberately does not package, publish or notify. After the
experiment passes, port only the new patch and SHA to master and submit the
two-header upstream PR with honest evidence.
