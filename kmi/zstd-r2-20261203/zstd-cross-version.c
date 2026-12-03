/* Host-only test of the actual kernel wrapper sources (not ARM64 execution). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <linux/zstd.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed: %s (%s:%d)\n", #x, __FILE__, __LINE__); exit(1); } } while (0)
static void *alloc(void *opaque, size_t n) { (void)opaque; return malloc(n); }
static void release(void *opaque, void *p) { (void)opaque; free(p); }

static unsigned char *read_file(const char *path, size_t *size)
{
    FILE *f = fopen(path, "rb");
    long n;
    unsigned char *p;
    CHECK(f);
    CHECK(fseek(f, 0, SEEK_END) == 0);
    n = ftell(f);
    CHECK(n > 0 && n <= 1024 * 1024);
    CHECK(fseek(f, 0, SEEK_SET) == 0);
    *size = (size_t)n;
    p = malloc(*size);
    CHECK(p && fread(p, 1, *size, f) == *size);
    CHECK(fclose(f) == 0);
    return p;
}

static void write_file(const char *path, const void *buf, size_t size)
{
    FILE *f = fopen(path, "wb");
    CHECK(f && fwrite(buf, 1, size, f) == size);
    CHECK(fclose(f) == 0);
}

int main(int argc, char **argv)
{
    size_t n, dict_size = 0, frame_n = 0, result, csize, dsize, ddict_size = 0;
    unsigned char *input, *dict = NULL, *frame = NULL, *output = NULL;
    void *cw = NULL, *dw = NULL;
    zstd_cctx *c = NULL;
    zstd_dctx *d = NULL;
    zstd_cdict *cd = NULL;
    zstd_ddict *dd = NULL;
    zstd_custom_mem mem = {alloc, release, NULL};
    zstd_parameters params;
    int level, encode;
    CHECK(argc == 6);
    CHECK(!strcmp(argv[1], "encode") || !strcmp(argv[1], "decode"));
    encode = !strcmp(argv[1], "encode");
    level = atoi(argv[2]);
    input = read_file(argv[3], &n);
    if (strcmp(argv[5], "-")) dict = read_file(argv[5], &dict_size);
    params = zstd_get_params(level, n);
    csize = zstd_cctx_workspace_bound(&params.cParams);
    dsize = zstd_dctx_workspace_bound();
    CHECK(!zstd_is_error(csize) && csize > 0 && csize < 256 * 1024 * 1024);
    CHECK(!zstd_is_error(dsize) && dsize > 0 && dsize < 256 * 1024 * 1024);

    if (encode) {
        size_t bound = zstd_compress_bound(n);
        CHECK(!zstd_is_error(bound) && bound < 1024 * 1024);
        frame = malloc(bound);
        CHECK(frame);
        if (dict) {
            c = zstd_create_cctx_advanced(mem);
            cd = zstd_create_cdict_byreference(dict, dict_size,
                    zstd_get_cparams(level, n, dict_size), mem);
            CHECK(c && cd);
            result = zstd_compress_using_cdict(c, frame, bound, input, n, cd);
        } else {
            cw = malloc(csize);
            CHECK(cw);
            c = zstd_init_cctx(cw, csize);
            CHECK(c);
            result = zstd_compress_cctx(c, frame, bound, input, n, &params);
        }
        CHECK(!zstd_is_error(result) && result > 0 && result <= bound);
        frame_n = result;
        write_file(argv[4], frame, frame_n);
    } else {
        frame = read_file(argv[4], &frame_n);
        output = malloc(n);
        CHECK(output);
        if (dict) {
            d = zstd_create_dctx_advanced(mem);
            dd = zstd_create_ddict_byreference(dict, dict_size, mem);
            CHECK(d && dd);
            ddict_size = ZSTD_sizeof_DDict(dd);
            result = zstd_decompress_using_ddict(d, output, n, frame, frame_n, dd);
        } else {
            dw = malloc(dsize);
            CHECK(dw);
            d = zstd_init_dctx(dw, dsize);
            CHECK(d);
            result = zstd_decompress_dctx(d, output, n, frame, frame_n);
        }
        CHECK(!zstd_is_error(result) && result == n);
        CHECK(memcmp(output, input, n) == 0);
    }
    printf("%u,%d,%zu,%zu,%zu,%zu,%zu,%zu,%zu,%zu\n",
           (unsigned)ZSTD_VERSION_NUMBER, level, n, dict_size, csize, dsize,
           zstd_cstream_workspace_bound(&params.cParams),
           zstd_dstream_workspace_bound(n), ddict_size, frame_n);
    if (cd) zstd_free_cdict(cd);
    if (dd) zstd_free_ddict(dd);
    if (dict && c) zstd_free_cctx(c);
    if (dict && d) zstd_free_dctx(d);
    free(cw); free(dw); free(input); free(dict); free(frame); free(output);
    return 0;
}
