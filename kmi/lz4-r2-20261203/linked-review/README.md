# LZ4 R2: linked ABI diagnosis and immutable control reuse

Run 47185917933 (5725cb58) built both ARM64 Images. Its verified candidate
and control artifacts each contain 17,453 linked exports and all 19 LZ4
object CRCs matching linked providers. Strict comparison rejected three
HC CRC changes and two selected BTF shapes; Kconfig is identical. No
compiler errors in this run.

The exact old/new .symtypes records and kernel genksyms replay prove
38/38 object CRCs and bidirectional replay of the three changed CRCs
from the one changed record s#LZ4HC_CCtx_internal. All 15 lz4.o export
CRCs and type records are identical; HC non-streaming compression is
unchanged. Internal size 262192 -> 262200, dirty is removed and
hasWorkspace is added; the surrounding LZ4_streamHC_u allocation
remains 262200 bytes. Only the internal and containing BTF shapes
change. The prepared tree's source scan found no external references
to the internal state or removed helpers. The old minimum work buffer
and HC fallback behavior were tested on the host.

Recompute all 34,360 imports from the previously captured active
firmware (593 distinct modules, 399 early-boot duplicate copies),
against both actual linked tables: 29,900 vmlinux and 4,460
module-provided CRCs match in each, no LZ4-prefix direct imports or
undefined references, no unresolved imports. The module snapshot
was not refreshed in this turn. Scope remains the measured firmware,
not arbitrary external/future modules or indirect/runtime behavior.

Evidence: causal-review.json includes the archive digests, original
engine input hashes, actual type records, and exact replay results.
The engine is the original pinned kernel genksyms with the previously
recorded replay harness, not a modified kernel CRC generator.

## Control reuse (LZ4 only)

The optional workflow input reuse_lz4_control defaults true. For
lz4-1111 the matrix then builds the candidate only. Before allocating
build resources, fetch the exact control artifact 15766539176 from
run 47185917933, control job 144537711915, at 5725cb58. Verify origin,
successful job/steps, artifact metadata, ZIP SHA256 and all 28
evidence-file hashes. The overall reference run was red because its
candidate failed strict KMI; the control job was green.

Require the original control-producing build recipe fingerprint,
patches/lib Git tree identities and policydb adapter blob. Compare
candidate source, tool, AFDO and other recorded fingerprints against
the pinned control before compiling Image. Recheck all normal linked
CRC, Kconfig, source and BTF predicates after build. The final report
explicitly identifies PINNED_CONTROL rather than a same-run control.
The artifact expires 2027-01-02; missing, expired or changed evidence
fails closed, with no silent fallback. Set reuse_lz4_control=false
for a fresh LZ4 pair. Other profiles are unchanged. Updating the
control recipe or its inputs requires fresh control and pin review.

Local replay using the exact saved archives reproduces the original
strict rejection and every existing comparison predicate. The 15
preflight predicates pass; injected unrelated source drift fails
before compilation. All 66 infrastructure tests and actionlint pass,
and ZSTD's earlier artifact replay remains 41/41 PASS. The updated
reuse workflow has not yet been executed on GitHub Actions. The
historical source manifest does not cover every possible build input;
reusing a control is evidence-based comparison, not a bit-for-bit
reproducible-build or runtime proof.

No LZ4 ABI exception, source change to the library, flashable output,
or device action is authorized by this commit. The already-built
candidate should be reviewed before repeating compilation.
