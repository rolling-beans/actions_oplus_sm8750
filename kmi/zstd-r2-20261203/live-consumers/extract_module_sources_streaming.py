"""Read-only input snapshots; extract module metadata to disk with bounded RAM."""
from pathlib import Path, PurePosixPath
import ctypes as C
import ctypes.util
import hashlib
import json
import re
import shutil
import stat
import struct
import sys
import tarfile

ROOT=Path(sys.argv[1])
SUFFIXES=(".ko",".ko.gz",".ko.xz",".ko.zst")
LIMIT=256*1024*1024
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def wanted(n): return n.endswith(SUFFIXES) or re.fullmatch(r"modules\.(?:load[^/]*|dep|alias|softdep|order|builtin(?:\.modinfo)?)", PurePosixPath(n).name)
def safe_path(name):
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts:raise ValueError(f"unsafe archive member: {name!r}")
    return p
def dest(root,name):
    name=safe_path(name)
    p=root.joinpath(*name.parts)
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): raise ValueError(f"duplicate member: {name}")
    return p
def legacy_lz4(source,target):
    lib=C.CDLL(ctypes.util.find_library("lz4"))
    f=lib.LZ4_decompress_safe
    f.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int];f.restype=C.c_int
    total=0;block=8*1024*1024;blocks=0
    with source.open("rb") as raw,target.open("xb") as dst:
        assert raw.read(4)==bytes.fromhex("02214c18")
        out=C.create_string_buffer(block)
        while True:
            hdr=raw.read(4)
            if not hdr:break
            assert len(hdr)==4
            n=struct.unpack("<I",hdr)[0]
            if n==0:
                assert not raw.read(1);break
            assert n<=block+block//255+16
            data=raw.read(n);assert len(data)==n
            size=f(data,out,n,block)
            assert 0<size<=block,("lz4 failure",size)
            total+=size;blocks+=1;assert total<=LIMIT
            dst.write(memoryview(out).cast("B")[:size])
        assert raw.tell()==source.stat().st_size and blocks
    return total,blocks

def cpio_modules(source,root):
    files=archives=regular=0;modules=[];lists=[];seen=set()
    align=lambda n:(n+3)//4*4
    nbytes=source.stat().st_size
    with source.open("rb") as raw:
        while raw.tell()<nbytes:
            pos=raw.tell()
            hdr=raw.read(110)
            if not hdr:break
            if hdr[0]==0:
                # Padding between concatenated newc archives; skip zeros without
                # loading the complete ramdisk.
                k=next((i for i,x in enumerate(hdr) if x),None)
                if k is None:continue
                raw.seek(pos+k);continue
            assert len(hdr)==110 and hdr[:6] in (b"070701",b"070702"),("bad cpio magic",pos,hdr[:16].hex())
            fields=[int(hdr[6+8*i:14+8*i],16) for i in range(13)]
            mode,size,nsz,crc=fields[1],fields[6],fields[11],fields[12]
            assert 0<nsz<=4096
            namebuf=raw.read(nsz);assert len(namebuf)==nsz and namebuf[-1]==0
            name=namebuf[:-1].decode("utf-8")
            start=align(raw.tell());end=start+size
            assert end<=nbytes
            raw.seek(start)
            if name=="TRAILER!!!":
                assert size==0;archives+=1;raw.seek(align(end));continue
            files+=1
            keep=stat.S_ISREG(mode) and wanted(name)
            if stat.S_ISREG(mode):regular+=1
            if keep:
                key=safe_path(name).as_posix()
                assert key not in seen;seen.add(key)
                assert size>0 or not key.endswith(SUFFIXES)
                p=dest(root,key)
                (modules if key.endswith(SUFFIXES) else lists).append(key)
                out=p.open("xb")
            else:out=None
            if keep or hdr[:6]==b"070702":
                left=size;checksum=0
                try:
                    while left:
                        data=raw.read(min(left,1024*1024));assert data
                        if hdr[:6]==b"070702":checksum=(checksum+sum(data))&0xffffffff
                        if out:out.write(data)
                        left-=len(data)
                    if hdr[:6]==b"070702":assert checksum==crc
                finally:
                    if out:out.close()
            raw.seek(align(end))
        assert archives>0 and raw.tell()==nbytes,(archives,raw.tell(),nbytes)
    return {"cpio_archives":archives,"cpio_entries":files,"regular_entries":regular,
            "module_paths":sorted(modules),"load_metadata_paths":sorted(lists)}

def main():
    out=ROOT/"sources";out.mkdir()
    counts={}
    with tarfile.open(ROOT/"module-roots.tar","r:") as tf:
        seen=set()
        for m in tf:
            p=safe_path(m.name)
            if p.parts[0] not in ("vendor_dlkm","system_dlkm"):raise ValueError("unexpected archive root")
            if m.isfile() and wanted(p.as_posix()):
                assert p.as_posix() not in seen;seen.add(p.as_posix())
                assert m.size<=32*1024*1024
                f=tf.extractfile(m);assert f is not None
                path=dest(out,p.as_posix())
                with path.open("xb") as file:shutil.copyfileobj(f,file,1024*1024)
                assert path.stat().st_size==m.size
        for label in ("vendor_dlkm","system_dlkm"):
            files=[p.relative_to(out/label).as_posix() for p in (out/label).rglob("*") if p.is_file()]
            counts[label]={"module_paths":sorted(p for p in files if p.endswith(SUFFIXES)),
                           "load_metadata_paths":sorted(p for p in files if not p.endswith(SUFFIXES))}
            print(label,len(counts[label]["module_paths"]),flush=True)
    assert len(counts["vendor_dlkm"]["module_paths"])==498
    assert len(counts["system_dlkm"]["module_paths"])==95
    rs,off,kind,name,*board=struct.unpack("<III32s16I",(ROOT/"vendor-table.bin").read_bytes())
    assert off==0 and kind==1 and not any(board)
    assert rs==(ROOT/"vendor-ramdisk.bin").stat().st_size
    for label,file in (("vendor_boot","vendor-ramdisk.bin"),("init_boot","init-ramdisk.bin")):
        b=ROOT/file;decoded=ROOT/(label+".cpio")
        size,blocks=legacy_lz4(b,decoded)
        row=cpio_modules(decoded,out/label)
        row.update({"compressed_sha256":sha(b),"compressed_size":b.stat().st_size,"decompressed_size":size,"lz4_blocks":blocks})
        counts[label]=row
        print(label,"modules",len(row["module_paths"]),"metadata",len(row["load_metadata_paths"]),"ramdisk bytes",size,flush=True)
    (ROOT/"source-inventory.json").write_text(json.dumps(counts,indent=2)+"\n")
    print("SOURCE_EXTRACTION_PASS",flush=True)
if __name__=="__main__":main()
