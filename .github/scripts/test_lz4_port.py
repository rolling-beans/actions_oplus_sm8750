#!/usr/bin/env python3
"""Exercise the actual port's compiled C code, not the upstream userspace library."""
import ctypes as C
import hashlib
import json
import random
import sys
from pathlib import Path

P=C.c_void_p
I=C.c_int
Z=C.c_size_t
U=C.c_uint
class Lib:
    def __init__(self,path):
        self.lib=C.CDLL(str(path),mode=C.RTLD_LOCAL)
        self.fn={}
        signatures={
          'LZ4_versionNumber':(I,[]),'LZ4_sizeofState':(I,[]),'LZ4_sizeofStateHC':(I,[]),
          'LZ4_compressBound':(I,[I]),'LZ4_decoderRingBufferSize':(I,[I]),
          'LZ4_compress_default':(I,[P,P,I,I,P]),
          'LZ4_compress_fast':(I,[P,P,I,I,I,P]),
          'LZ4_compress_HC':(I,[P,P,I,I,I,P]),
          'LZ4_compress_destSize':(I,[P,P,C.POINTER(I),I,P]),
          'LZ4_decompress_safe':(I,[P,P,I,I]),
          'LZ4_decompress_safe_partial':(I,[P,P,I,I,I]),
          'LZ4_arm64_decompress_safe':(C.c_ssize_t,[P,P,Z,Z,C.c_bool]),
          'LZ4_arm64_decompress_safe_partial':(C.c_ssize_t,[P,P,Z,Z,C.c_bool]),
          'LZ4_initStream':(P,[P,Z]),'LZ4_initStreamHC':(P,[P,Z]),
          'LZ4_resetStreamHC':(None,[P,I]),'LZ4_resetStreamHC_fast':(None,[P,I]),
          'LZ4_compress_HC_extStateHC_fastReset':(I,[P,P,P,I,I,I]),
          'LZ4_compress_fast_continue':(I,[P,P,P,I,I,I]),
          'LZ4_compress_HC_continue':(I,[P,P,P,I,I]),
          'LZ4_setStreamDecode':(I,[P,P,I]),
          'LZ4_decompress_safe_continue':(I,[P,P,P,I,I]),
          'LZ4_loadDict':(I,[P,P,I]),'LZ4_loadDictHC':(I,[P,P,I]),
          'LZ4_decompress_safe_usingDict':(I,[P,P,I,I,P,I]),
          'host_reset':(None,[I]),'host_allocations':(U,[]),'host_frees':(U,[]),
          'host_live':(U,[]),'host_failures':(U,[]),'host_last_size':(Z,[])}
        for name,(result,args) in signatures.items():
            f=getattr(self.lib,name); f.restype=result; f.argtypes=args; self.fn[name]=f
    def __getattr__(self,k):return self.fn[k]

class Guard:
    def __init__(self,n,fill=0xa5):
        self.n=n; self.g=64
        self.raw=C.create_string_buffer(n+2*self.g)
        self.addr=C.addressof(self.raw)+self.g
        C.memset(C.addressof(self.raw),0x6d,self.g)
        C.memset(self.addr,fill,n)
        C.memset(self.addr+n,0x93,self.g)
        assert self.addr%8==0
    def check(self):
        assert C.string_at(self.addr-self.g,self.g)==bytes([0x6d])*self.g
        assert C.string_at(self.addr+self.n,self.g)==bytes([0x93])*self.g
    def bytes(self,n=None):return C.string_at(self.addr,self.n if n is None else n)

def balanced(lib):
    assert lib.host_live()==0
    assert lib.host_allocations()==lib.host_frees()

def samples(n):
    rng=random.Random(500+n)
    return [bytes(n),(b'abcdefghij'*((n+9)//10))[:n],rng.randbytes(n),
            (rng.randbytes(1024)*((n+1023)//1024))[:n]]

def compress(lib,src,mode):
    n=len(src); work=Guard(lib.LZ4_sizeofStateHC() if mode>0 else lib.LZ4_sizeofState())
    out=Guard(lib.LZ4_compressBound(n)); lib.host_reset(0)
    if mode==0: size=lib.LZ4_compress_default(src,out.addr,n,out.n,work.addr)
    elif mode<0: size=lib.LZ4_compress_fast(src,out.addr,n,out.n,-mode,work.addr)
    else:size=lib.LZ4_compress_HC(src,out.addr,n,out.n,mode,work.addr)
    assert 0<size<=out.n,(mode,n,size)
    work.check();out.check();balanced(lib)
    return out.bytes(size)

def decode(lib,encoded,src):
    n=len(src);out=Guard(n)
    assert lib.LZ4_decompress_safe(encoded,out.addr,len(encoded),n)==n
    assert out.bytes()==src;out.check()
    out=Guard(n)
    assert lib.LZ4_arm64_decompress_safe(encoded,out.addr,len(encoded),n,False)==n
    assert out.bytes()==src;out.check()
    target=max(1,n//3);out=Guard(target)
    assert lib.LZ4_decompress_safe_partial(encoded,out.addr,len(encoded),target,target)==target
    assert out.bytes()==src[:target];out.check()
    out=Guard(target)
    assert lib.LZ4_arm64_decompress_safe_partial(encoded,out.addr,len(encoded),target,False)==target
    assert out.bytes()==src[:target];out.check()

def stream(enc,dec,hc,ring_margin):
    block=4096;count=96
    rng=random.Random(180)
    dictionary=rng.randbytes(65536)
    data=b''.join(dictionary[(i*16384)%65536:(i*16384)%65536+block] if i%7 else rng.randbytes(block) for i in range(count))
    src=C.create_string_buffer(data)
    cw=Guard(enc.LZ4_sizeofStateHC() if hc else enc.LZ4_sizeofState())
    dw=Guard(32);ring=Guard(65536+ring_margin+block)
    assert (enc.LZ4_initStreamHC if hc else enc.LZ4_initStream)(cw.addr,cw.n)
    if hc:enc.LZ4_resetStreamHC_fast(cw.addr,9)
    assert dec.LZ4_setStreamDecode(dw.addr,None,0)==1
    pos=0;wraps=0
    for i in range(count):
        c=Guard(enc.LZ4_compressBound(block));p=C.addressof(src)+i*block
        if hc:k=enc.LZ4_compress_HC_continue(cw.addr,p,c.addr,block,c.n)
        else:k=enc.LZ4_compress_fast_continue(cw.addr,p,c.addr,block,c.n,1)
        assert 0<k<=c.n
        if ring.n-pos<block:pos=0;wraps+=1
        assert dec.LZ4_decompress_safe_continue(dw.addr,c.addr,ring.addr+pos,k,block)==block
        assert C.string_at(ring.addr+pos,block)==data[i*block:(i+1)*block],(hc,i,ring_margin)
        pos+=block;c.check();ring.check();cw.check();dw.check()
    assert wraps>0
    return count,wraps

def main(old_path,new_path):
    libs=[Lib(old_path),Lib(new_path)]
    assert [l.LZ4_versionNumber() for l in libs]==[11000,11101]
    sizes=[{'fast':l.LZ4_sizeofState(),'hc':l.LZ4_sizeofStateHC(),
            'ring_margin':l.LZ4_decoderRingBufferSize(4096)-65536-4096} for l in libs]
    assert all(x['fast']==16416 and x['hc']==262200 for x in sizes)
    cases=encoded_count=decode_count=0
    for n in (64,4096,16384,65536,131072):
        for src in samples(n):
            for mode in (0,-4,2,3,9,10,11,12):
                cases+=1
                for enc in libs:
                    data=compress(enc,src,mode);encoded_count+=1
                    for dec in libs:
                        decode(dec,data,src);decode_count+=4
    # Cross-version dictionary decoding with a caller-provided stream.
    dictionary=random.Random(23).randbytes(65536)
    src=dictionary[32768:36864]
    dictionary_count=0
    for enc in libs:
        for hc in (False,True):
            cw=Guard(enc.LZ4_sizeofStateHC() if hc else enc.LZ4_sizeofState())
            assert (enc.LZ4_initStreamHC if hc else enc.LZ4_initStream)(cw.addr,cw.n)
            if hc:
                enc.LZ4_resetStreamHC_fast(cw.addr,9)
                assert enc.LZ4_loadDictHC(cw.addr,dictionary,len(dictionary))==len(dictionary)
            else:assert enc.LZ4_loadDict(cw.addr,dictionary,len(dictionary))==len(dictionary)
            out=Guard(enc.LZ4_compressBound(len(src)))
            k=(enc.LZ4_compress_HC_continue(cw.addr,src,out.addr,len(src),out.n) if hc
               else enc.LZ4_compress_fast_continue(cw.addr,src,out.addr,len(src),out.n,1))
            assert 0<k<len(src)//4
            for dec in libs:
                d=Guard(len(src))
                assert dec.LZ4_decompress_safe_usingDict(out.addr,d.addr,k,len(src),dictionary,len(dictionary))==len(src)
                assert d.bytes()==src;d.check();dictionary_count+=1
            cw.check();out.check()
    streams=blocks=wraps=0
    for enc in libs:
        for dec in libs:
            for hc in (False,True):
                for margin in sorted({14,dec.LZ4_decoderRingBufferSize(4096)-65536-4096}):
                    n,w=stream(enc,dec,hc,margin);streams+=1;blocks+=n;wraps+=w
    # Kernel callers still allocate only the minimum HC workspace.
    l=libs[1];hc=l.LZ4_sizeofStateHC();src=b'abcd'*4096;out=Guard(l.LZ4_compressBound(len(src)))
    checks=0
    for level in (10,11,12):
        work=Guard(hc);l.host_reset(0);l.LZ4_resetStreamHC(work.addr,level)
        k=l.LZ4_compress_HC_extStateHC_fastReset(work.addr,src,out.addr,len(src),out.n,level)
        assert k>0 and l.host_allocations()>0 and l.host_last_size()==65584
        balanced(l);work.check();out.check();checks+=1
        l.host_reset(1)
        assert l.LZ4_compress_HC(src,out.addr,len(src),out.n,level,work.addr)==0 and l.host_failures()==1
        balanced(l);work.check();out.check();checks+=1
        ext=Guard(hc+65584);l.host_reset(0);assert l.LZ4_initStreamHC(ext.addr,ext.n)
        k=l.LZ4_compress_HC_extStateHC_fastReset(ext.addr,src,out.addr,len(src),out.n,level)
        assert k>0 and l.host_allocations()==0
        balanced(l);ext.check();out.check();checks+=1
    destcases=0
    for enc in libs:
        src=random.Random(700).randbytes(16384)
        for budget in (64,255,4096,8192):
            cw=Guard(enc.LZ4_sizeofState());out=Guard(budget);n=I(len(src))
            k=enc.LZ4_compress_destSize(src,out.addr,C.byref(n),budget,cw.addr)
            assert 0<k<=budget and 0<n.value<=len(src)
            for dec in libs:decode(dec,out.bytes(k),src[:n.value]);destcases+=1
            cw.check();out.check()
    for l in libs:balanced(l)
    print(json.dumps({'status':'PASS','versions':[l.LZ4_versionNumber() for l in libs],
      'workspaces':sizes,'input_mode_cases':cases,'encoded_blocks':encoded_count,
      'block_decode_checks':decode_count,'dictionary_cross_checks':dictionary_count,
      'stream_cases':streams,'stream_blocks':blocks,'ring_wraps':wraps,
      'hc_allocation_checks':checks,'destsize_cross_checks':destcases,
      'limits':['host x86_64 C paths only','ARM64 wrappers tested without NEON acceleration','canary checks are not sanitizer or full memory-safety proof']},indent=2))
if __name__=='__main__':main(*sys.argv[1:])
