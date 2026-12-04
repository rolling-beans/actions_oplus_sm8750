/* Host-side regression test using the upstream kernel wrapper stubs. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <linux/zstd.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed: %s\n", #x); return 1; } } while (0)
static void *alloc(void *opaque, size_t n) { (void)opaque; return malloc(n); }
static void release(void *opaque, void *p) { (void)opaque; free(p); }

int main(void)
{
    char literals[9] = {'x'};
    char compressed[8192], decompressed[4096];
    zstd_custom_mem mem = {alloc, release, NULL};
    zstd_sequence seqs[] = {
        {.offset = 1, .litLength = 1, .matchLength = 4095, .rep = 0},
        {.offset = 0, .litLength = 0, .matchLength = 0, .rep = 0}
    };
    zstd_cctx *c = zstd_create_cctx_advanced(mem);
    zstd_dctx *d = zstd_create_dctx_advanced(mem);
    size_t r;
    CHECK(c && d);
    CHECK(!zstd_is_error(zstd_cctx_set_param(c, ZSTD_c_blockDelimiters,
                                             ZSTD_sf_explicitBlockDelimiters)));
    r = zstd_compress_sequences_and_literals(c, compressed, sizeof(compressed),
                                           seqs, 2, literals, 1, 1, 4096);
    CHECK(zstd_is_error(r));
    CHECK(zstd_get_error_code(r) == ZSTD_error_workSpace_tooSmall);
    r = zstd_compress_sequences_and_literals(c, compressed, sizeof(compressed),
                                           seqs, 2, literals, 1, 8, 4096);
    CHECK(zstd_is_error(r));
    CHECK(zstd_get_error_code(r) == ZSTD_error_workSpace_tooSmall);
    r = zstd_compress_sequences_and_literals(c, compressed, sizeof(compressed),
                                           seqs, 2, literals, 1, 9, 4096);
    CHECK(!zstd_is_error(r));
    CHECK(zstd_decompress_dctx(d, decompressed, sizeof(decompressed),
                               compressed, r) == sizeof(decompressed));
    for (size_t i = 0; i < sizeof(decompressed); ++i) CHECK(decompressed[i] == 'x');
    zstd_free_cctx(c);
    zstd_free_dctx(d);
    puts("ZSTD_LITERAL_CAPACITY_0_7_REJECT_8_ROUNDTRIP_PASS");
    return 0;
}
