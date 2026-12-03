#!/usr/bin/env python3
"""Explicit kernel adapter for upstream LZ4 1.11.1. No source outside 4 files changed."""
import re
import sys
from pathlib import Path

def once(s,old,new):
    if s.count(old)!=1:raise ValueError(f"expected unique anchor: {old[:100]!r}: {s.count(old)}")
    return s.replace(old,new,1)
def regex_once(s,pattern,replace):
    t,n=re.subn(pattern,replace,s,flags=re.M)
    if n!=1:raise ValueError(f"expected unique regex: {pattern!r}: {n}")
    return t
def span(s,name):
    pat=r"(?m)^[ \t]*(?:(?:static|LZ4_FORCE_INLINE|LZ4_FORCE_O2|inline|int|void|ssize_t|size_t|char)\s+)*"+re.escape(name)+r"\s*\([^;{}]*?\)\s*\{"
    # Permit the ordinary return-type token on the previous line.
    matches=list(re.finditer(pat,s))
    if len(matches)!=1:raise ValueError(f"{name}: {len(matches)} definitions")
    m=matches[0]; start=m.start(); b=m.end()-1
    token=re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]',re.S)
    depth=0
    for t in token.finditer(s,b):
        if t.group()=='{':depth+=1
        elif t.group()=='}':
            depth-=1
            if depth==0:return start,t.end()
    raise ValueError(f"unterminated function: {name}")
def function(s,name):
    a,b=span(s,name);return s[a:b]
def repl_fn(s,name,new):
    a,b=span(s,name);return s[:a]+new+s[b:]
def decl(s,name):
    m=list(re.finditer(r"(?m)^LZ4LIB_API\s+(?:int|ssize_t)\s+"+name+r"\s*\([^;]*\);",s))
    if len(m)!=1:raise ValueError(f"declaration {name}: {len(m)}")
    return m[0].group()
def drop_between(s,start,end):
    a=s.index(start);b=s.index(end,a);return s[:a]+s[b:]

# Match C comments and literals as indivisible tokens so the rename changes
# only actual identifier tokens, not commentary or string content.
CURRENT_TOKEN = re.compile(
    r"/\*.*?\*/|//[^\n]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|\bcurrent\b", re.S
)

def fix_kernel_macro_collisions(s):
    # Both local index declarations and their references are new in 1.11.1.
    # This is deliberately tied to the exact pinned upstream input.
    assert s.count("U32 const current = ") == 2
    assert not re.search(r"\blz4CurrentIndex\b", s)
    count = sum(m.group() == "current" for m in CURRENT_TOKEN.finditer(s))
    assert count == 17, count
    s = CURRENT_TOKEN.sub(lambda m: "lz4CurrentIndex" if m.group() == "current" else m.group(), s)
    # Linux compiler_attributes.h defines the bare token noinline as a
    # macro; the reserved attribute spelling is not macro-expanded.
    return once(s, "static __attribute__((noinline))",
                   "static __attribute__((__noinline__))")

def generate(old,new):
    outputs={}
    b={n:(old/n).read_text() for n in ('lz4.c','lz4.h','lz4hc.c','lz4hc.h')}
    u={n:(new/n).read_text() for n in b}
    h=u['lz4.h']
    h=once(h,'''#include <stddef.h>   /* size_t */
#if defined(__cplusplus) || (defined (__STDC_VERSION__) && (__STDC_VERSION__ >= 199901L) /* C99 */)
#  include <stdint.h>   /* private definitions */
#endif''','''#include <linux/types.h>
#include <linux/limits.h>
#include <linux/compiler.h>
#include <linux/export.h>
#include <linux/string.h>
#include <linux/errno.h>''')
    h=once(h,'#define LZ4_H_2983827168210\n','#define LZ4_H_2983827168210\n\n#include "lz4armv8/lz4accel.h"\n\n#define LZ4_FORCE_INLINE static inline __attribute__((always_inline))\n')
    h=once(h,'/*! LZ4_FREESTANDING :','''/* Linux kernel freestanding memory primitives. */
#define LZ4_memcpy(dst, src, size) __builtin_memcpy(dst, src, size)
#define LZ4_memset(dst, val, size) __builtin_memset(dst, val, size)
#define LZ4_memmove(dst, src, size) __builtin_memmove(dst, src, size)

/*! LZ4_FREESTANDING :''')
    h=once(h,'#  define LZ4_HEAPMODE 0\n#  define LZ4HC_HEAPMODE 0','#  define LZ4_HEAPMODE 1\n#  define LZ4HC_HEAPMODE 1')
    for n in ('LZ4_compress_fast','LZ4_compress_default','LZ4_compress_destSize'):
        h=once(h,decl(h,n),decl(b['lz4.h'],n))
    h=once(h,'/*! LZ4_decompress_safe_usingDict() :',decl(b['lz4.h'],'LZ4_arm64_decompress_safe_partial')+'\n'+decl(b['lz4.h'],'LZ4_arm64_decompress_safe')+'\n\n/*! LZ4_decompress_safe_usingDict() :')
    # Preserve the kernel type aliases rather than creating needless token-level CRC drift.
    h=regex_once(h,r'#if defined\(__cplusplus\) \|\| \(defined \(__STDC_VERSION__\) && \(__STDC_VERSION__ >= 199901L\) /\* C99 \*/\)\n  typedef int8_t[^\n]*\n(?:[^\n]*\n)*?#endif\n',
                  'typedef int8_t LZ4_i8;\ntypedef uint8_t LZ4_byte;\ntypedef uint16_t LZ4_u16;\ntypedef uint32_t LZ4_u32;\n')
    # These two public kernel constants moved into upstream's static section.
    macros='#define LZ4_ACCELERATION_DEFAULT 1\n#define LZ4_ACCELERATION_MAX 65537\n'
    h=once(h,macros,'')
    h=once(h,'/*-************************************\n*  Simple Functions','/* Kernel callers use these constants without LZ4_STATIC_LINKING_ONLY. */\n'+macros+'\n/*-************************************\n*  Simple Functions')
    outputs['lz4.h']=h
    hc=u['lz4hc.h']
    hc=once(hc,decl(hc,'LZ4_compress_HC'),decl(b['lz4hc.h'],'LZ4_compress_HC'))
    outputs['lz4hc.h']=hc

    c=fix_kernel_macro_collisions(u['lz4.c'])
    c=once(c,'#  define LZ4_HEAPMODE 0','#  define LZ4_HEAPMODE 1')
    c=once(c,'#  include <string.h>   /* memset, memcpy */','#  include <linux/string.h>   /* memset, memcpy */')
    c=once(c,'#include <limits.h>','#include <linux/limits.h>')
    c=once(c,'# include <stdint.h>','# include <linux/types.h>')
    c=once(c,'#  define ALLOC(s)          lz4_error_memory_allocation_is_disabled\n#  define ALLOC_AND_ZERO(s) lz4_error_memory_allocation_is_disabled\n#  define FREEMEM(p)        lz4_error_memory_allocation_is_disabled','''#  if defined(LZ4_COMMONDEFS_ONLY)
     /* HC optimal parser: retain the existing kernel heap fallback. */
#    define ALLOC(s)          kzalloc((s), GFP_KERNEL)
#    define FREEMEM(p)        kfree(p)
#  else
#    define ALLOC(s)          lz4_error_memory_allocation_is_disabled
#    define FREEMEM(p)        lz4_error_memory_allocation_is_disabled
#  endif
#  define ALLOC_AND_ZERO(s) lz4_error_memory_allocation_is_disabled''')
    for n in ('LZ4_compress_fast','LZ4_compress_default','LZ4_compress_destSize'):
        c=repl_fn(c,n,function(b['lz4.c'],n))
    # Upstream added a safe decoder loop and explicit negative error classes.
    # Preserve those changes while allowing the old NEON helper to resume at
    # a completed sequence boundary, with end pointers relative to original buffers.
    orig=function(c,'LZ4_decompress_generic')
    resume=once(orig,'LZ4_decompress_generic(','__LZ4_decompress_generic(')
    resume=once(resume,'char* const dst,\n                 int srcSize,','char* const dst,\n                 const BYTE* ip, BYTE* op,\n                 int srcSize,')
    resume=once(resume,'{   const BYTE* ip = (const BYTE*) src;\n        const BYTE* const iend = ip + srcSize;\n\n        BYTE* op = (BYTE*) dst;\n        BYTE* const oend = op + outputSize;','{   const BYTE* const iend = (const BYTE*)src + srcSize;\n        BYTE* const oend = (BYTE*)dst + outputSize;')
    c=once(c,orig,resume+'\n\n'+function(b['lz4.c'],'LZ4_decompress_generic'))
    anchor='        result = LZ4_decompress_safe(source, dest, compressedSize, maxOutputSize);'
    c=once(c,anchor,'''#if defined(CONFIG_ARM64) && defined(CONFIG_KERNEL_MODE_NEON)
        result = LZ4_arm64_decompress_safe(source, dest, compressedSize, maxOutputSize, false);
#else
'''+anchor+'\n#endif')
    # The previously ported ARM64 assembly and dispatch source remain byte-identical.
    wrappers=[]
    for n in ('LZ4_arm64_decompress_safe_partial','LZ4_arm64_decompress_safe'):
        f=function(b['lz4.c'],n)
        f=once(f,'\tssize_t ret;\n\n#ifdef __ARCH_HAS_LZ4_ACCELERATOR','''#ifdef __ARCH_HAS_LZ4_ACCELERATOR
    ssize_t ret;
#endif

    if (!source || !dest || inputSize > INT_MAX || outputSize > INT_MAX)
        return -EINVAL;

#ifdef __ARCH_HAS_LZ4_ACCELERATOR''')
        wrappers.append(f)
    # Insert the complete wrappers after the continuing decoder definition.
    a,e=span(c,'LZ4_decompress_safe_continue')
    c=c[:e]+'\n\n'+'\n\n'.join(wrappers)+c[e:]
    c=drop_between(c,'/* obsolete compression functions */','/*\nThese decompression functions')
    # Keep exactly the old exported symbol set.
    for n in re.findall(r'^EXPORT_SYMBOL\((\w+)\);',b['lz4.c'],re.M):
        _,e=span(c,n);c=c[:e]+'\nEXPORT_SYMBOL('+n+');'+c[e:]
    outputs['lz4.c']=c

    c=u['lz4hc.c']
    c=once(c,'#include <limits.h>','#include <linux/limits.h>\n#include <linux/slab.h>')
    c=repl_fn(c,'LZ4_compress_HC',function(b['lz4hc.c'],'LZ4_compress_HC'))
    c=drop_between(c,'/* Wrappers for deprecated compression functions */','/* Deprecated streaming functions */')
    for n in re.findall(r'^EXPORT_SYMBOL\((\w+)\);',b['lz4hc.c'],re.M):
        _,e=span(c,n);c=c[:e]+'\nEXPORT_SYMBOL('+n+');'+c[e:]
    outputs['lz4hc.c']=c
    for n in ('lz4.c','lz4hc.c'):
        assert sorted(re.findall(r'^EXPORT_SYMBOL\((\w+)\);',outputs[n],re.M))==sorted(re.findall(r'^EXPORT_SYMBOL\((\w+)\);',b[n],re.M))
    return outputs

if __name__=='__main__':
    old,new,out=map(Path,sys.argv[1:4])
    out.mkdir(parents=True,exist_ok=True)
    for n,s in generate(old,new).items():(out/n).write_text(s)
    print("LZ4_KERNEL_ADAPTER_GENERATED")
