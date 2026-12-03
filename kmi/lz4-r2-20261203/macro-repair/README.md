# LZ4 1.11.1 kernel macro collision repair

CI run 47178204507 (head 1b49686e) stopped in the explicit LZ4
object build. Control built successfully. All 12 LZ4 source hashes in the
failed candidate's verified artifact matched the retained local port, and
its host tests had passed. No linked candidate or KMI result exists.

The ARM64 compiler errors have two causes: asm/current.h defines current as
get_current(), while the new LZ4 compressor declares two local variables
named current; compiler_attributes.h defines noinline as an attribute, so
the upstream attribute((noinline)) spelling is expanded a second time.
The old host stubs did not reproduce either definition.

The exact old port reproduces both failures with these two kernel macro
definitions in the host header stand-in. The repair renames 17 actual C
identifier tokens (two declarations and their uses) to lz4CurrentIndex,
preserving comments and literals, and replaces the bare noinline attribute
token with __noinline__. Reversing these substitutions reproduces the
old lz4.c byte-for-byte; the other 11 scoped files and upstream inputs are
unchanged. Neither global kernel macro is undefined. No warning suppression,
CRC changes, or ABI exemptions were added.

Old lz4.c SHA-256:
4cd04f42b61d4e7b8f5667fa5675472076457ca9754889d069da81a6ccd4837d

Repaired lz4.c SHA-256:
8dcba60ab895fb64a10bf45526de313e1a91ab4c91be0d9f473648e8d663cbef

The reproducible adapter and exact source contract are updated; host
compilation now includes both macro stubs and treats attribute and
strict-prototype diagnostics as errors. Paired source admission requires
the macro regression test evidence. The entire previous host test suite
passed again (2560 block decode checks, 1152 stream blocks, 9 HC allocation
checks). All 52 gate/source tests pass (13+7+19+13). These are host tests,
not a new ARM64 compile; fresh paired CI is required. Strict KMI comparison
is unchanged; no boot or flash authorization.
