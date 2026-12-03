"""Run same-version and cross-version round trips over kernel wrapper host builds."""
import ctypes as C
import ctypes.util
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
versions=("157","160")
levels=(1,3,7,12,19,22)
sizes=(4096,16384,65536,131072)
def sha(b): return hashlib.sha256(b).hexdigest()
def random_bytes(seed,n):
    return hashlib.shake_256(seed.encode()).digest(n)
def sample(i):
    # Similar structured documents with distinct values and a stable common prefix.
    text=(f'{{"record":{i:08d},"status":"active","kind":"kernel-zstd-test",'
          f'"partition":"sample{i%17}","message":"compression workspace and dictionary validation",'
          f'"checksum":"{sha(str(i).encode())}"}}\n').encode()
    return (text*4)[:512]
def dictionary():
    lib=C.CDLL(ctypes.util.find_library("zstd"))
    lib.ZDICT_trainFromBuffer.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.POINTER(C.c_size_t),C.c_uint]
    lib.ZDICT_trainFromBuffer.restype=C.c_size_t
    lib.ZDICT_isError.argtypes=[C.c_size_t];lib.ZDICT_isError.restype=C.c_uint
    lib.ZSTD_versionNumber.restype=C.c_uint
    samples=[sample(i) for i in range(256)]
    buf=C.create_string_buffer(b"".join(samples))
    lengths=(C.c_size_t*len(samples))(*map(len,samples))
    out=C.create_string_buffer(8192)
    result=lib.ZDICT_trainFromBuffer(out,len(out),buf,lengths,len(samples))
    assert not lib.ZDICT_isError(result), result
    data=out.raw[:result]
    assert data[:4]==bytes.fromhex("37a430ec")
    return data,lib.ZSTD_versionNumber()

def test(executable,mode,level,input,frame,dictfile):
    r=subprocess.run([str(executable),mode,str(level),str(input),str(frame),str(dictfile)],check=True,text=True,capture_output=True,timeout=60)
    fields=list(map(int,r.stdout.strip().split(',')))
    return dict(zip(("version","level","size","dict_size","cworkspace","dworkspace","cstream_workspace","dstream_workspace","ddict_size","frame_size"),fields,strict=True))

def run():
    records=[]; dictdata,trainer=dictionary()
    with tempfile.TemporaryDirectory(prefix="zstd-cross-",dir=root) as work:
        p=Path(work); ds={"raw":p/"raw.dict","trained":p/"trained.dict"}
        ds["raw"].write_bytes(random_bytes("raw-dictionary",4096))
        ds["trained"].write_bytes(dictdata)
        cases=[]
        for n in sizes:
            cases.extend([(n,"zero",bytes(n)),(n,"repeat",(b"android-kernel-zstd\x00"*n)[:n]),
                (n,"random",random_bytes(f"random-{n}",n)),
                (n,"mixed",b"".join(random_bytes(f"mixed-{n}-{i}",512) if i%2 else b"A"*512 for i in range(n//512)))])
        for n,pattern,data in cases:
            for level in levels:
                records.append(run_case(p,n,pattern,data,level,"none","-"))
        for kind,df in ds.items():
            for n in (4096,16384):
                data=(df.read_bytes()*((n//df.stat().st_size)+1))[:n] if kind=="raw" else (b"".join(sample(i) for i in range(300,400))*2)[:n]
                for level in (1,3,7):
                    records.append(run_case(p,n,kind,data,level,kind,df))
    result={"scope":"host execution of exact kernel wrapper sources; not device or ARM64 runtime evidence",
            "versions":versions,"trainer_version":trainer,"trained_dictionary_sha256":sha(dictdata),
            "cases":records}
    return result

def run_case(p,n,pattern,data,level,kind,dictfile):
    assert len(data)==n
    input=p/"input";input.write_bytes(data)
    row={"size":n,"pattern":pattern,"level":level,"dictionary":kind,"input_sha256":sha(data),"encode":{},"decode":{}}
    for v in versions:
        exe=root/"host"/v/"test-api"
        frame=p/(v+".zst")
        r=test(exe,"encode",level,input,frame,dictfile)
        row["encode"][v]=r
        for w in versions:
            result=test(root/"host"/w/"test-api","decode",level,input,frame,dictfile)
            row["decode"][v+"->"+w]=result
    return row

out=run()
rows=out["cases"]
for kind in ("none","raw","trained"):
    subset=[r for r in rows if r["dictionary"]==kind]
    print(kind,"cases",len(subset),"encode",2*len(subset),"decode",4*len(subset))
for field in ("cworkspace","dworkspace","cstream_workspace","dstream_workspace"):
    changes=[r["encode"]["160"][field]-r["encode"]["157"][field] for r in rows]
    print(field,"diff range",min(changes),max(changes),"changed",sum(x!=0 for x in changes),"/",len(changes))
for kind in ("raw","trained"):
    vals={v:sorted({r["decode"][v+"->"+v]["ddict_size"] for r in rows if r["dictionary"]==kind}) for v in versions}
    print(kind,"ddict_size",vals)
print("CROSS_VERSION_ROUNDTRIP_PASS",len(rows),"cases,",4*len(rows),"decode checks")
(root/"cross-version-report.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
