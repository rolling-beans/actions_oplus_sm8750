#!/usr/bin/env python3
"""Compare the two recorded BTF graphs, including all ordered references. Only these two snapshots.
Usage: python3 -B compare_btf.py DIR_357 DIR_358 (each contains diag.zip)
"""
import hashlib
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
import zipfile, struct,collections, re, json,sys
def btf(p):
    z=zipfile.ZipFile(p+'/diag.zip')
    return z.read(next(t for t in z.namelist() if t.endswith('/experiment-evidence/vmlinux.btf')))
a,b=map(btf,sys.argv[1:])
assert hashlib.sha256(a).hexdigest() == '26132b7973a688ca851e6ecd38a4e028482fe615061d0b8122154a2304c11ca6'
assert hashlib.sha256(b).hexdigest() == '867bf0b5ea137ed48555645b0cb7ec15f03da2d55b7f6e399d172726a50fac42'
assert struct.unpack_from('<HBBIIIII',a)==(0xeb9f,1,0,24,0,4191312,4191312,2925632)
assert len(a)==len(b)==7116968 and a[:24]==b[:24]
p=24+4191312
assert a[p:].count(b'__initstub__kmod_nomount__671_3177_nomount_init5') == 1
assert a[p:].replace(b'__initstub__kmod_nomount__671_3177_nomount_init5',b'__initstub__kmod_nomount__671_3182_nomount_init5')==b[p:]
def parse(buf):
    arr=[((),())]
    cursor=24
    while cursor<p:
        name,info,target=struct.unpack_from('<III',buf,cursor)
        kind=(info>>24)&31
        n=info&65535
        assert 1<=kind<=19
        x,y={1:(4,0),3:(12,0),4:(0,12),5:(0,12),6:(0,8),13:(0,8),14:(4,0),15:(0,12),17:(4,0),19:(0,12)}.get(kind,(0,0))
        end=cursor+12+x+n*y
        w=list(struct.unpack_from('<%dI'%((end-cursor)//4),buf,cursor))
        # Keep every non-reference word, including offsets into the aligned string tables.
        pos=[]
        if kind in (2,8,9,10,11,12,13,14,17,18):pos=[2]
        if kind==3:pos=[3,4]
        if kind in (4,5):pos=list(range(4,len(w),3))
        if kind==13:pos+=list(range(4,len(w),2))
        if kind==15:pos=list(range(3,len(w),3))
        refs=tuple(w[i] for i in pos)
        for i in pos:w[i]=0
        arr.append((tuple(w),refs))
        cursor=end
    assert cursor==p
    return arr
X,Y=parse(a),parse(b)
assert len(X)==len(Y)
def classify(x,y):
    table={}
    return [[table.setdefault(k,len(table)) for k in s] for s in (x,y)]
def step(ar,c):
    return [(c[i],tuple(c[k] for k in ns)) for i,(_,ns) in enumerate(ar)]
# Partition nodes using the non-reference words and refine on ordered edge colors.
u,v=classify([x for x,y in X],[x for x,y in Y])
for it in range(101):
    assert collections.Counter(u)==collections.Counter(v),it
    nu,nv=classify(step(X,u),step(Y,v))
    if (nu,nv)==(u,v):break
    u,v=nu,nv
else:raise ValueError("no convergence")
def index(colors):
    ix=collections.defaultdict(list)
    for i,c in enumerate(colors):ix[c].append(i)
    return ix
A,B=index(u),index(v)
match={i:j for k in A for i,j in zip(A[k],B[k],strict=True)}
bad=[i for i,j in match.items() if X[i][0]!=Y[j][0] or tuple(match[t] for t in X[i][1])!=Y[j][1]]
# Refinement alone is insufficient. Verify a concrete one-to-one assignment, including cycles.
assert not bad and match[0] == 0 and len(set(match.values())) == len(match) == len(X)
print(json.dumps(dict(records=len(X)-1, moved=sum(i!=j for i,j in match.items()),
                      edges=sum(len(r) for _,r in X), edge_mismatches=len(bad),
                      refinement_rounds=it, normalized_initstub_names=1,
                      raw_byte_equal=a==b),indent=2))
