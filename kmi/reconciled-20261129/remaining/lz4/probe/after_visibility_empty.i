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
 int LZ4_versionNumber(
 void);
 const char *LZ4_versionString(
 void);
 int LZ4_compress_default(const char *src, char *dst, int srcSize,
        int dstCapacity, void *wrkmem);
 int LZ4_decompress_safe(const char *src, char *dst,
       int compressedSize, int dstCapacity);
 int LZ4_compressBound(int inputSize);
 int LZ4_compress_fast(const char *src, char *dst, int srcSize,
     int dstCapacity, int acceleration, void *wrkmem);
 int LZ4_sizeofState(void);
 int LZ4_compress_fast_extState(void *state, const char *src,
       char *dst, int srcSize,
       int dstCapacity, int acceleration);
 int LZ4_compress_destSize(const char *src, char *dst,
         int *srcSizePtr, int targetDstSize, void *wrkmem);
 int LZ4_decompress_safe_partial(const char *src, char *dst,
        int srcSize, int targetOutputSize,
        int dstCapacity);
typedef union LZ4_stream_u LZ4_stream_t;
 LZ4_stream_t *LZ4_createStream(void);
 int LZ4_freeStream(LZ4_stream_t *streamPtr);
 void LZ4_resetStream_fast(LZ4_stream_t *streamPtr);
 int LZ4_loadDict(LZ4_stream_t *streamPtr, const char *dictionary,
       int dictSize);
 int LZ4_loadDictSlow(LZ4_stream_t *streamPtr, const char *dictionary,
    int dictSize);
 void LZ4_attach_dictionary(LZ4_stream_t *workingStream,
          const LZ4_stream_t *dictionaryStream);
 int LZ4_compress_fast_continue(LZ4_stream_t *streamPtr,
       const char *src, char *dst,
       int srcSize, int dstCapacity,
       int acceleration);
 int LZ4_saveDict(LZ4_stream_t *streamPtr, char *safeBuffer,
       int maxDictSize);
typedef union LZ4_streamDecode_u LZ4_streamDecode_t;
 LZ4_streamDecode_t *LZ4_createStreamDecode(void);
 int LZ4_freeStreamDecode(LZ4_streamDecode_t *LZ4_stream);
 int LZ4_setStreamDecode(LZ4_streamDecode_t *LZ4_streamDecode,
       const char *dictionary, int dictSize);
 int LZ4_decoderRingBufferSize(int maxBlockSize);
 int
LZ4_decompress_safe_continue(LZ4_streamDecode_t *LZ4_streamDecode,
        const char *src, char *dst, int srcSize,
        int dstCapacity);
 ssize_t LZ4_arm64_decompress_safe_partial(const void *source,
           void *dest,
           size_t inputSize,
           size_t outputSize,
           bool dip);
 ssize_t LZ4_arm64_decompress_safe(const void *source, void *dest,
          size_t inputSize,
          size_t outputSize, bool dip);
 int LZ4_decompress_safe_usingDict(const char *src, char *dst,
          int srcSize, int dstCapacity,
          const char *dictStart,
          int dictSize);
 int LZ4_decompress_safe_partial_usingDict(
 const char *src, char *dst, int compressedSize, int targetOutputSize,
 int maxOutputSize, const char *dictStart, int dictSize);
typedef int8_t LZ4_i8;
typedef uint8_t LZ4_byte;
typedef uint16_t LZ4_u16;
typedef uint32_t LZ4_u32;
typedef struct LZ4_stream_t_internal LZ4_stream_t_internal;
struct LZ4_stream_t_internal {
 LZ4_u32 hashTable[(1 << (14 - 2))];
 const LZ4_byte *dictionary;
 const LZ4_stream_t_internal *dictCtx;
 LZ4_u32 currentOffset;
 LZ4_u32 tableType;
 LZ4_u32 dictSize;
};
union LZ4_stream_u {
 char minStateSize[((1UL << (14)) + 32)];
 LZ4_stream_t_internal internal_donotuse;
};
 LZ4_stream_t *LZ4_initStream(void *stateBuffer, size_t size);
typedef struct {
 const LZ4_byte *externalDict;
 const LZ4_byte *prefixEnd;
 size_t extDictSize;
 size_t prefixSize;
} LZ4_streamDecode_t_internal;
union LZ4_streamDecode_u {
 char minStateSize[32];
 LZ4_streamDecode_t_internal internal_donotuse;
};
__attribute__((deprecated("use LZ4_compress_default() instead")))
 int LZ4_compress(const char *src, char *dest, int srcSize);
__attribute__((deprecated("use LZ4_compress_default() instead")))
 int LZ4_compress_limitedOutput(const char *src, char *dest,
       int srcSize, int maxOutputSize);
__attribute__((deprecated("use LZ4_compress_fast_extState() instead")))
 int LZ4_compress_withState(void *state, const char *source,
          char *dest, int inputSize);
__attribute__((deprecated("use LZ4_compress_fast_extState() instead")))
 int LZ4_compress_limitedOutput_withState(void *state,
          const char *source,
          char *dest, int inputSize,
          int maxOutputSize);
__attribute__((deprecated("use LZ4_compress_fast_continue() instead")))
 int LZ4_compress_continue(LZ4_stream_t *LZ4_streamPtr,
         const char *source, char *dest,
         int inputSize);
__attribute__((deprecated("use LZ4_compress_fast_continue() instead")))
 int LZ4_compress_limitedOutput_continue(LZ4_stream_t *LZ4_streamPtr,
         const char *source,
         char *dest, int inputSize,
         int maxOutputSize);
__attribute__((deprecated("use LZ4_decompress_fast() instead")))
 int LZ4_uncompress(const char *source, char *dest, int outputSize);
__attribute__((deprecated("use LZ4_decompress_safe() instead")))
 int LZ4_uncompress_unknownOutputSize(const char *source, char *dest,
      int isize, int maxOutputSize);
__attribute__((deprecated("Use LZ4_createStream() instead")))
 void *LZ4_create(char *inputBuffer);
__attribute__((deprecated("Use LZ4_createStream() instead")))
 int LZ4_sizeofStreamState(void);
__attribute__((deprecated("Use LZ4_resetStream() instead")))
 int LZ4_resetStreamState(void *state, char *inputBuffer);
__attribute__((deprecated("Use LZ4_saveDict() instead")))
 char *LZ4_slideInputBuffer(void *state);
__attribute__((deprecated("use LZ4_decompress_safe_usingDict() instead")))
 int LZ4_decompress_safe_withPrefix64k(const char *src, char *dst,
       int compressedSize,
       int maxDstSize);
__attribute__((deprecated("use LZ4_decompress_fast_usingDict() instead")))
 int LZ4_decompress_fast_withPrefix64k(const char *src, char *dst,
       int originalSize);
__attribute__((deprecated("This function is deprecated and unsafe. Consider using LZ4_decompress_safe_partial() instead")))
 int LZ4_decompress_fast(const char *src, char *dst,
       int originalSize);
__attribute__((deprecated("This function is deprecated and unsafe. Consider migrating towards LZ4_decompress_safe_continue() instead. " "Note that the contract will change (requires block's compressed size, instead of decompressed size)")))
 int
LZ4_decompress_fast_continue(LZ4_streamDecode_t *LZ4_streamDecode,
        const char *src, char *dst, int originalSize);
__attribute__((deprecated("This function is deprecated and unsafe. Consider using LZ4_decompress_safe_partial_usingDict() instead")))
 int LZ4_decompress_fast_usingDict(const char *src, char *dst,
          int originalSize,
          const char *dictStart,
          int dictSize);
 void LZ4_resetStream(LZ4_stream_t *streamPtr);
 int LZ4_compress_HC(const char *src, char *dst, int srcSize,
          int dstCapacity, int compressionLevel,
          void *wrkmem);
 int LZ4_sizeofStateHC(void);
 int LZ4_compress_HC_extStateHC(void *stateHC, const char *src,
       char *dst, int srcSize,
       int maxDstSize, int compressionLevel);
 int LZ4_compress_HC_destSize(void *stateHC, const char *src,
     char *dst, int *srcSizePtr,
     int targetDstSize,
     int compressionLevel);
typedef union LZ4_streamHC_u LZ4_streamHC_t;
 LZ4_streamHC_t *LZ4_createStreamHC(void);
 int LZ4_freeStreamHC(LZ4_streamHC_t *streamHCPtr);
 void LZ4_resetStreamHC_fast(LZ4_streamHC_t *streamHCPtr,
           int compressionLevel);
 int LZ4_loadDictHC(LZ4_streamHC_t *streamHCPtr,
         const char *dictionary, int dictSize);
 int LZ4_compress_HC_continue(LZ4_streamHC_t *streamHCPtr,
     const char *src, char *dst, int srcSize,
     int maxDstSize);
 int
LZ4_compress_HC_continue_destSize(LZ4_streamHC_t *LZ4_streamHCPtr,
      const char *src, char *dst, int *srcSizePtr,
      int targetDstSize);
 int LZ4_saveDictHC(LZ4_streamHC_t *streamHCPtr, char *safeBuffer,
         int maxDictSize);
 void
LZ4_attach_HC_dictionary(LZ4_streamHC_t *working_stream,
    const LZ4_streamHC_t *dictionary_stream);
typedef struct LZ4HC_CCtx_internal LZ4HC_CCtx_internal;
struct LZ4HC_CCtx_internal {
 LZ4_u32 hashTable[(1 << 15)];
 LZ4_u16 chainTable[(1 << 16)];
 const LZ4_byte *end;
 const LZ4_byte *prefixStart;
 const LZ4_byte *dictStart;
 LZ4_u32 dictLimit;
 LZ4_u32 lowLimit;
 LZ4_u32 nextToUpdate;
 short compressionLevel;
 LZ4_i8 favorDecSpeed;
 LZ4_i8 dirty;
 const LZ4HC_CCtx_internal *dictCtx;
};
union LZ4_streamHC_u {
 char minStateSize[262200];
 LZ4HC_CCtx_internal internal_donotuse;
};
 LZ4_streamHC_t *LZ4_initStreamHC(void *buffer, size_t size);
__attribute__((deprecated("use LZ4_compress_HC() instead")))
 int LZ4_compressHC(const char *source, char *dest, int inputSize);
__attribute__((deprecated("use LZ4_compress_HC() instead")))
 int LZ4_compressHC_limitedOutput(const char *source, char *dest,
         int inputSize, int maxOutputSize);
__attribute__((deprecated("use LZ4_compress_HC() instead")))
 int LZ4_compressHC2(const char *source, char *dest, int inputSize,
          int compressionLevel);
__attribute__((deprecated("use LZ4_compress_HC() instead")))
 int LZ4_compressHC2_limitedOutput(const char *source, char *dest,
          int inputSize, int maxOutputSize,
          int compressionLevel);
__attribute__((deprecated("use LZ4_compress_HC_extStateHC() instead")))
 int LZ4_compressHC_withStateHC(void *state, const char *source,
       char *dest, int inputSize);
__attribute__((deprecated("use LZ4_compress_HC_extStateHC() instead")))

int LZ4_compressHC_limitedOutput_withStateHC(void *state, const char *source,
          char *dest, int inputSize,
          int maxOutputSize);
__attribute__((deprecated("use LZ4_compress_HC_extStateHC() instead")))
 int LZ4_compressHC2_withStateHC(void *state, const char *source,
        char *dest, int inputSize,
        int compressionLevel);
__attribute__((deprecated("use LZ4_compress_HC_extStateHC() instead")))

int LZ4_compressHC2_limitedOutput_withStateHC(void *state, const char *source,
           char *dest, int inputSize,
           int maxOutputSize,
           int compressionLevel);
__attribute__((deprecated("use LZ4_compress_HC_continue() instead")))
 int LZ4_compressHC_continue(LZ4_streamHC_t *LZ4_streamHCPtr,
           const char *source, char *dest,
           int inputSize);
__attribute__((deprecated("use LZ4_compress_HC_continue() instead")))
 int
LZ4_compressHC_limitedOutput_continue(LZ4_streamHC_t *LZ4_streamHCPtr,
          const char *source, char *dest,
          int inputSize, int maxOutputSize);
__attribute__((deprecated("use LZ4_createStreamHC() instead")))
 void *LZ4_createHC(const char *inputBuffer);
__attribute__((deprecated("use LZ4_freeStreamHC() instead")))
 int LZ4_freeHC(void *LZ4HC_Data);
__attribute__((deprecated("use LZ4_saveDictHC() instead")))
 char *LZ4_slideInputBufferHC(void *LZ4HC_Data);
__attribute__((deprecated("use LZ4_compress_HC_continue() instead")))
 int LZ4_compressHC2_continue(void *LZ4HC_Data, const char *source,
     char *dest, int inputSize,
     int compressionLevel);
__attribute__((deprecated("use LZ4_compress_HC_continue() instead")))
 int LZ4_compressHC2_limitedOutput_continue(void *LZ4HC_Data,
            const char *source,
            char *dest, int inputSize,
            int maxOutputSize,
            int compressionLevel);
__attribute__((deprecated("use LZ4_createStreamHC() instead")))
 int LZ4_sizeofStreamStateHC(void);
__attribute__((deprecated("use LZ4_initStreamHC() instead")))
 int LZ4_resetStreamStateHC(void *state, char *inputBuffer);
 void LZ4_resetStreamHC(LZ4_streamHC_t *streamHCPtr,
      int compressionLevel);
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
