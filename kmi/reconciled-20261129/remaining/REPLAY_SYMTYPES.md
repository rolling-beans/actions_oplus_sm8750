# Replaying captured kernel CRC type graphs

`replay_symtypes.py` runs the original `export_symbol` / `expand_and_crc_sym`
implementation from the captured, pinned `scripts/genksyms/genksyms.c`.
The small `replay_genksyms.c` harness imports an already parsed `.symtypes`
table with the original `read_reference` function and marks those records
declared before exporting the requested roots. It does not change the CRC
algorithm, struct/enum/typedef traversal, or repeated-reference handling.
The C parser is not used because the records are already parsed. Its unused
entry point has a stub solely to satisfy linking of the original source.

This is an offline analysis executable. It is never installed into a kernel
build or a module loader; it does not rewrite kernel source or symbol CRCs.

## Invocation

Provide the full captured table and the exact captured source, with its
`genksyms.h` next to it. Only the tiny host analysis harness is compiled:

```sh
python3 replay_symtypes.py \
  --symtypes path/to/object.symtypes \
  --genksyms-source path/to/scripts/genksyms/genksyms.c \
  --expected-symvers path/to/.object.o.cmd \
  --opaque 's#ZSTD_CCtx_s' \
  --out replay.json
```

Use `--engine path/to/replay_genksyms` to reuse a previously built harness.
Omit all replacement options to verify just the captured baseline. By
default every untagged export record is replayed; repeat `--symbol NAME`
to select particular roots.

`--expected-symvers` accepts captured `.cmd` / `#SYMVER` text or standard
`vmlinux.symvers` records. Every requested baseline root must match, or the
command fails before writing a result report.

For a precise non-opaque replacement, supply `--replace-json replacements.json`:

```json
{
  "s#timer_rand_state": "struct timer_rand_state { unsigned long last_time ; long last_delta , last_delta2 ; }"
}
```

The wrapper deliberately requires existing type keys, preserves every
unselected line, and rejects changes to export-root declarations. Added
records or more complex source reconstruction require an explicitly reviewed
extension; they are not silently accepted.

Use `--variant-out variant.symtypes` to retain the diagnostic variant and
`--dump` to record the expanded token streams. JSON output records input,
source, harness and executable hashes; exact changed type records; baseline
and variant CRCs; actual changed exports; and the reference verification.

## Interpretation

A successful baseline replay verifies the captured type graph against the
compiler-generated version records. A one-record counterfactual that changes
only the expected exports can isolate a CRC cause. It does not establish
runtime behavior, byte-identical machine code, ABI layout compatibility, or
acceptance by the phone's actual module imports.

For LRNG, captured `add_disk_randomness` reproduces `0xf6e7347d`. Restoring
only the old `timer_rand_state` definition produces `0x45100154`, not the
historical STG `0x09626c97`; the one-record explanation is therefore rejected.
See `lrng/timer-causal-replay.json` for all seven baseline CRC checks.

The later real classic/LRNG object pair closes the question: transferring its
23 measured complete-versus-opaque records and 158 extra dependencies returns
the classic/STG CRC; the reverse opacity transfer returns the actual LRNG CRC.
Both real captures have an opaque `timer_rand_state`. See
`lrng/pair-causal-replay.json` and `lrng/LRNG_ANALYSIS.md` for the final result.
