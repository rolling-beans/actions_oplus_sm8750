# LZ4 1.11.1 independent preflight (research only)

Profile: lz4-1111. Same control kernel, Clang r563880c, build-tools, ZSTD 1.5.7 and the remaining inputs. The existing zstd-160 reviewed admission is not applied. The workflow retains its no-flashable-artifact policy.

The 1.10.0 kernel port was reconstructed from the pinned kernel and existing LZ4 patch. All 11 files present in the previous source manifest matched the successful CI control byte-for-byte. The assembly file was absent from that historical manifest; the exact reconstructed assembly and dispatch source are retained, and the new experiment records their hashes explicitly.

Adaptation is reproducible from four pinned upstream source files and the existing kernel wrappers. It keeps caller-provided fast/HC state, the 19 exports, kernel type aliases, kernel heap fallback for high HC levels, the existing ARM64 accelerator dispatch and assembly. No userspace allocator is linked into the kernel. The generic decoder is updated, with the original buffer origins preserved when resuming after the ARM64 helper. The host tests do not execute that helper.

The minimum HC workspace remains 262200 bytes. Upstream optional extended HC state adds 65584 bytes; callers using the legacy workspace continue to allocate the high-level parser buffer from the heap. The decoder ring recommendation changes from 14 to 64 bytes of extra margin; cross-version streaming tests include the old ring size.

The original 593-module active-firmware snapshot has no LZ4-prefixed versioned imports or undefined references, including the early boot duplicates. This does not authorize an ABI exception, establish correctness of indirect callers, or cover future firmware. The full-tree caller scan, ARM64 build, all 19 object/linked CRCs, five required LZ4 BTF types, full selected layouts, and historical and paired KMI gates remain pending fresh CI. Any unexpected CRC, configuration, layout or source delta fails closed. No whitelist or CRC manipulation.

Host preflight is GCC x86_64 with explicit kernel header/allocator stubs, 160 input/mode cases, 320 compressed blocks and 2560 decode checks, 1152 stream blocks including 60 wraps, 8 dictionary cross-checks, 16 destination-size cross-checks and 9 HC allocation/reset/failure checks. Max measured static/bounded individual stack frame 496 -> 528 bytes. These measurements do not prove ARM64 stack usage, full memory safety or runtime compatibility.

The two helpers LZ4HC_searchExtDict and LZ4_loadDict_internal became static upstream; neither is exported in the current kernel. LZ4_loadDictSlow is still present. The full prepared kernel is scanned for references to the removed globals and internal state before application. Source scan is deliberately conservative; an unreviewed hit blocks application and is retained for diagnosis.
