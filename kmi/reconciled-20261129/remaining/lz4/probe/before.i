typedef unsigned char __u8;
typedef __u8 u8;
typedef u8 uint8_t;
typedef __signed__ char __s8;
typedef __s8 s8;
typedef s8 int8_t;
typedef unsigned short __u16;
typedef __u16 u16;
typedef u16 uint16_t;
typedef unsigned int __u32;
typedef __u32 u32;
typedef u32 uint32_t;
typedef unsigned long __kernel_ulong_t;
typedef __kernel_ulong_t __kernel_size_t;
typedef __kernel_size_t size_t;
typedef long __kernel_long_t;
typedef __kernel_long_t __kernel_ssize_t;
typedef __kernel_ssize_t ssize_t;
typedef struct {
 uint32_t hashTable[(1 << (14 -2))];
 uint32_t currentOffset;
 uint32_t initCheck;
 const uint8_t *dictionary;
 uint8_t *bufferStart;
 uint32_t dictSize;
} LZ4_stream_t_internal;
typedef union {
 unsigned long long table[((1 << (14 - 3)) + 4)];
 LZ4_stream_t_internal internal_donotuse;
} LZ4_stream_t;
typedef struct {
 unsigned int hashTable[(1 << (16 - 1))];
 unsigned short chainTable[(1<<16)];
 const unsigned char *end;
 const unsigned char *base;
 const unsigned char *dictBase;
 unsigned int dictLimit;
 unsigned int lowLimit;
 unsigned int nextToUpdate;
 unsigned int compressionLevel;
} LZ4HC_CCtx_internal;
typedef union {
 size_t table[(262192 / sizeof(size_t))];
 LZ4HC_CCtx_internal internal_donotuse;
} LZ4_streamHC_t;
typedef struct {
 const uint8_t *externalDict;
 size_t extDictSize;
 const uint8_t *prefixEnd;
 size_t prefixSize;
} LZ4_streamDecode_t_internal;
typedef union {
 unsigned long long table[4];
 LZ4_streamDecode_t_internal internal_donotuse;
} LZ4_streamDecode_t;
static inline int LZ4_compressBound(size_t isize)
{
 return ( (unsigned int)(isize) > (unsigned int)0x7E000000 ? 0 : (isize) + ((isize)/255) + 16);
}
int LZ4_compress_default(const char *source, char *dest, int inputSize,
 int maxOutputSize, void *wrkmem);
int LZ4_compress_fast(const char *source, char *dest, int inputSize,
 int maxOutputSize, int acceleration, void *wrkmem);
int LZ4_compress_destSize(const char *source, char *dest, int *sourceSizePtr,
 int targetDestSize, void *wrkmem);
int LZ4_decompress_fast(const char *source, char *dest, int originalSize);
int LZ4_decompress_safe(const char *source, char *dest, int compressedSize,
 int maxDecompressedSize);
int LZ4_decompress_safe_partial(const char *source, char *dest,
 int compressedSize, int targetOutputSize, int maxDecompressedSize);
int LZ4_compress_HC(const char *src, char *dst, int srcSize, int dstCapacity,
 int compressionLevel, void *wrkmem);
void LZ4_resetStreamHC(LZ4_streamHC_t *streamHCPtr, int compressionLevel);
int LZ4_loadDictHC(LZ4_streamHC_t *streamHCPtr, const char *dictionary,
 int dictSize);
int LZ4_compress_HC_continue(LZ4_streamHC_t *streamHCPtr, const char *src,
 char *dst, int srcSize, int maxDstSize);
int LZ4_saveDictHC(LZ4_streamHC_t *streamHCPtr, char *safeBuffer,
 int maxDictSize);
void LZ4_resetStream(LZ4_stream_t *LZ4_stream);
int LZ4_loadDict(LZ4_stream_t *streamPtr, const char *dictionary,
 int dictSize);
int LZ4_saveDict(LZ4_stream_t *streamPtr, char *safeBuffer, int dictSize);
int LZ4_compress_fast_continue(LZ4_stream_t *streamPtr, const char *src,
 char *dst, int srcSize, int maxDstSize, int acceleration);
int LZ4_setStreamDecode(LZ4_streamDecode_t *LZ4_streamDecode,
 const char *dictionary, int dictSize);
int LZ4_decompress_safe_continue(LZ4_streamDecode_t *LZ4_streamDecode,
 const char *source, char *dest, int compressedSize,
 int maxDecompressedSize);
int LZ4_decompress_fast_continue(LZ4_streamDecode_t *LZ4_streamDecode,
 const char *source, char *dest, int originalSize);
int LZ4_decompress_safe_usingDict(const char *source, char *dest,
 int compressedSize, int maxDecompressedSize, const char *dictStart,
 int dictSize);
int LZ4_decompress_fast_usingDict(const char *source, char *dest,
 int originalSize, const char *dictStart, int dictSize);
__GENKSYMS_EXPORT_SYMBOL(LZ4_compress_HC);
__GENKSYMS_EXPORT_SYMBOL(LZ4_compress_HC_continue);
__GENKSYMS_EXPORT_SYMBOL(LZ4_compress_default);
__GENKSYMS_EXPORT_SYMBOL(LZ4_compress_fast);
__GENKSYMS_EXPORT_SYMBOL(LZ4_decompress_safe);
__GENKSYMS_EXPORT_SYMBOL(LZ4_decompress_safe_continue);
__GENKSYMS_EXPORT_SYMBOL(LZ4_decompress_safe_partial);
__GENKSYMS_EXPORT_SYMBOL(LZ4_loadDict);
__GENKSYMS_EXPORT_SYMBOL(LZ4_loadDictHC);
__GENKSYMS_EXPORT_SYMBOL(LZ4_setStreamDecode);
