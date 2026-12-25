/* Host-only codec workload. Each non-uniform page is a new, independent block. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <linux/zstd.h>
#include <linux/lzo.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed at %d: %s\n", __LINE__, #x); exit(1); } } while (0)
enum { P = 4096, CAP = 8192, HUGE = 3625, PASSES = 7 };
enum codec { RLE, LZO, LZ4, K, KD, ZSTD, HC, COUNT };
extern int LZ4_compress_default(const char *, char *, int, int, void *);
extern int LZ4_compress_HC(const char *, char *, int, int, int, void *);
extern int LZ4_decompress_safe(const char *, char *, int, int);
extern unsigned lz4k_encode_state_bytes_min(void), lz4kd_encode_state_bytes_min(void);
extern int lz4k_encode(void *, const void *, void *, unsigned, unsigned, unsigned);
extern int lz4kd_encode(void *, const void *, void *, unsigned, unsigned, unsigned);
extern int lz4k_decode(const void *, void *, unsigned, unsigned);
extern int lz4kd_decode(const void *, void *, unsigned, unsigned);

static zstd_cctx *zc;
static zstd_dctx *zd;
static zstd_parameters params;
static void *workspace[COUNT];

static uint64_t ns(void) {
    struct timespec t;
    CHECK(!clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t));
    return t.tv_sec * 1000000000ULL + t.tv_nsec;
}

static int encode(enum codec c, const void *src, void *dst) {
    size_t n = CAP;
    void *state = workspace[c];
    switch (c) {
    case RLE: CHECK(!lzorle1x_1_compress_safe(src, P, dst, &n, state)); break;
    case LZO: CHECK(!lzo1x_1_compress_safe(src, P, dst, &n, state)); break;
    case LZ4: return LZ4_compress_default(src, dst, P, CAP, state);
    case HC: return LZ4_compress_HC(src, dst, P, CAP, 9, state);
    case K: return lz4k_encode(state, src, dst, P, CAP, 0);
    case KD: return lz4kd_encode(state, src, dst, P, CAP, 0);
    case ZSTD:
        n = zstd_compress_cctx(zc, dst, CAP, src, P, &params);
        CHECK(!zstd_is_error(n));
        break;
    default: abort();
    }
    return n;
}

static int decode(enum codec c, const void *src, int len, void *dst) {
    size_t n = P;
    switch (c) {
    case RLE:
    case LZO: CHECK(!lzo1x_decompress_safe(src, len, dst, &n)); return n;
    case LZ4:
    case HC: return LZ4_decompress_safe(src, dst, len, P);
    case K: return lz4k_decode(src, dst, len, P);
    case KD: return lz4kd_decode(src, dst, len, P);
    case ZSTD: return zstd_decompress_dctx(zd, dst, P, src, len);
    default: abort();
    }
}

int main(int argc, char **argv) {
    CHECK(argc == 2);
    int pages = atoi(argv[1]);
    CHECK(pages > 0 && pages <= 8192);
    typedef unsigned char page[P], block[CAP];
    page *src = calloc(pages, P), *out = calloc(pages, P);
    block *buf = calloc(pages, CAP);
    uint16_t *lengths = calloc(pages, sizeof(*lengths));
    CHECK(src && out && buf && lengths);
    CHECK(fread(src, P, pages, stdin) == (size_t)pages && fgetc(stdin) == EOF);

    size_t sizes[COUNT] = {LZO1X_MEM_COMPRESS, LZO1X_MEM_COMPRESS, 16416,
                          lz4k_encode_state_bytes_min(), lz4kd_encode_state_bytes_min(), 0, 262200};
    params = zstd_get_params(1, P);
    sizes[ZSTD] = zstd_cctx_workspace_bound(&params.cParams);
    for (int c = 0; c < COUNT; c++) CHECK((workspace[c] = calloc(1, sizes[c])));
    zc = zstd_init_cctx(workspace[ZSTD], sizes[ZSTD]);
    size_t ds = zstd_dctx_workspace_bound();
    void *dmem = malloc(ds);
    CHECK(dmem && zc);
    zd = zstd_init_dctx(dmem, ds);
    CHECK(zd);

    /* Rotate order. One warm-up, then seven timed passes. Exclude validation. */
    for (int pass = 0; pass <= PASSES; pass++) {
        for (int index = 0; index < COUNT; index++) {
            enum codec c = (index + pass) % COUNT;
            uint64_t a = ns();
            for (int i = 0; i < pages; i++) {
                int n = encode(c, src[i], buf[i]);
                CHECK(n >= 0 && n <= CAP && (n || c == K || c == KD));
                /* Zero from K/KD leaves *dlen=8192 in the Crypto wrapper. */
                lengths[i] = n >= HUGE || n == 0 ? P : n;
            }
            uint64_t b = ns();
            for (int i = 0; i < pages; i++) {
                if (lengths[i] == P) memcpy(out[i], src[i], P);
                else CHECK(decode(c, buf[i], lengths[i], out[i]) == P);
            }
            uint64_t d = ns();
            CHECK(!memcmp(src, out, (size_t)pages * P));
            if (pass) {
                uint64_t row[3] = {c, b-a, d-b};
                CHECK(fwrite(row, sizeof(row), 1, stdout) == 1);
                CHECK(fwrite(lengths, sizeof(*lengths), pages, stdout) == (size_t)pages);
            }
            memset(out, 0xa5, (size_t)pages * P);
        }
    }
    for (int c = 0; c < COUNT; c++) free(workspace[c]);
    free(dmem); free(src); free(out); free(buf); free(lengths);
    return 0;
}
