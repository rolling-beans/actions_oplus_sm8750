# Actual RC1 package verification

Run 47234323705 at 4940028c60b284c296b27af56af47d0bc52978dd
completed successfully (both jobs, total 43m54s). The pinned control
was reused; no fresh control compilation. All four artifact archives
were retrieved and verified against their recorded SHA-256.

On the VPS the exact RC1 gate was replayed independently against the
actual linked candidate and immutable control. All 37 predicates pass,
and the entire paired report is identical to CI. The approval record
was independently regenerated and matches the transferred record.
The final AnyKernel3 archive contains only Image and the 12 pinned
installer files, with exact hashes and modes, no optional modules.
The Image member matches the KMI-approved transfer byte-for-byte.
Both the final ZIP hash and Image hash match the manifest.

The actual 17,453-export table, full recorded source manifest and
effective .config are byte-identical to the earlier combined-r2
build. Raw BTF differs, but the reviewed selected BTF shapes pass
the exact same contract. This is not a bit-identical Image or full
raw-BTF reproducibility claim. All 34,360 imports in the retained
593-module firmware inventory resolve against the actual RC1 table.
No fresh phone snapshot was taken. The installer remains without
an automatic model check; the package is an untested RC1 for PJZ110,
not an authorization to flash. Boot and runtime remain untested.

The package archive is artifact 15790871284 of run 47234323705.
Expiry 2027-01-03T00:56:41Z. Public records contain hashes and
aggregate evidence, not the proprietary module inventory or Image.
