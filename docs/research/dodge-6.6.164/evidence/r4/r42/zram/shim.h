#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdbool.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
#define unlikely(x) __builtin_expect(!!(x),0)
#define likely(x) __builtin_expect(!!(x),1)
#define EXPORT_SYMBOL(...)
#define EXPORT_SYMBOL_GPL(...)
#define MODULE_LICENSE(...)
#define MODULE_DESCRIPTION(...)
#define __LITTLE_ENDIAN 1
#define CONFIG_X86_64 1
#define CONFIG_HAVE_EFFICIENT_UNALIGNED_ACCESS 1
#define BUILD_BUG_ON(x) _Static_assert(!(x), #x)
#define min(x,y) ((x)<(y)?(x):(y))
#define min_t(t,x,y) min((t)(x),(t)(y))
#define ALIGN(x,s) (((x)+(s)-1)&~((__typeof__(x))(s)-1))
#define IS_ALIGNED(x,s) (!((x)&((s)-1)))
#define get_unaligned(p) ({__typeof__(*(p)) tmp_; memcpy((void *)&tmp_,p,sizeof(tmp_)); tmp_;})
#define put_unaligned(x,p) do { __typeof__(*(p)) value_=(x); memcpy((void *)(p),&value_,sizeof(value_)); } while(0)
#define get_unaligned_le16(p) get_unaligned((const u16 *)(p))
#define get_unaligned_le32(p) get_unaligned((const u32 *)(p))
#define put_unaligned_le32(x,p) put_unaligned(x,(u32 *)(p))
#define noinline __attribute__((__noinline__))
