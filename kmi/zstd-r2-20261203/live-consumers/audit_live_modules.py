"""Read-only local audit; no module loading. Publish aggregate only."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib, json, re, struct, subprocess, sys
import kmi_collect_android as collector

D=Path(sys.argv[1])
CI=Path(sys.argv[2])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def symvers(p):
    rows={}
    for line in p.read_text().splitlines():
        c,n,provider,kind,*ns=line.split()
        assert provider=="vmlinux" and n not in rows
        rows[n]=(c.lower(),provider,kind,*ns)
    return rows
def parse_kmod(p,option):
    r=subprocess.run(["modprobe",option,str(p)],text=True,capture_output=True,timeout=10)
    if r.returncode:
        # kmod reports ENODATA for valid modules with no exports. The
        # caller still requires exact equality with the independent ELF
        # parser and rejects any missing/unverified CRC in that parser.
        if option=="--show-exports" and not r.stdout.strip() and r.stderr.rstrip().endswith(": No data available"):
            return {}
        raise ValueError(f"{option}: {r.stderr[:150]}")
    result={}
    for line in r.stdout.splitlines():
        crc,name=line.split()
        assert re.fullmatch(r"0x[0-9a-fA-F]{1,8}",crc) and name not in result
        result[name]=f"0x{int(crc,16):08x}"
    return result
def undefined(raw):
    assert raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",raw,16)==(1,183)
    shoff=struct.unpack_from("<Q",raw,40)[0]
    entsize,count,shstrndx=struct.unpack_from("<HHH",raw,58)
    assert entsize==64 and 0<count<65536 and shoff+entsize*count<=len(raw)
    headers=[struct.unpack_from("<IIQQQQIIQQ",raw,shoff+i*entsize) for i in range(count)]
    def payload(i):
        assert 0<=i<count
        h=headers[i];assert h[1]!=8 and h[4]+h[5]<=len(raw)
        return raw[h[4]:h[4]+h[5]]
    result={}
    tables=0
    for i,h in enumerate(headers):
        if h[1]!=2:continue
        tables+=1
        syms,strings=payload(i),payload(h[6])
        assert h[9]==24 and len(syms)%24==0
        for off in range(24,len(syms),24):
            name,info,other,section,value,size=struct.unpack_from("<IBBHQQ",syms,off)
            bind=info>>4
            if section!=0 or bind not in (1,2):continue
            assert 0<name<len(strings)
            end=strings.find(b"\0",name);assert end>name
            name=strings[name:end].decode("ascii")
            result[name]="GLOBAL" if bind==1 else result.get(name,"WEAK")
    assert tables==1
    return result
def paths(label):
    return [p for p in (D/"sources"/label).rglob("*") if p.is_file() and p.name.endswith(collector.SUFFIXES)]

roots=json.loads((D/"source-inventory.json").read_text())
hashes=json.loads((D/"file-hashes-private.json").read_text())
oldroot,newroot=[next((CI/k).rglob("experiment-evidence")) for k in ("control","candidate")]
before,after=[symvers(p/"vmlinux.symvers") for p in (oldroot,newroot)]
assert len(before)==len(after)==17453
assert before.keys()==after.keys()
changed={s for s in before if before[s]!=after[s]}
assert len(changed)==13
library=json.loads((oldroot/"zstd-kmi/linked-report.json").read_text())["object_crc"]
assert len(library)==48 and changed<=library.keys()
assert all(before[k][0]==v for k,v in library.items())
source_paths={label:{r[1]:(r[0],r[2]) for r in hashes[label]} for label in hashes}
normal={**source_paths["system_dlkm"],**source_paths["vendor_dlkm"]}
assert all(normal[k][1]==v[1] for k,v in source_paths["vendor_boot"].items())
assert len(normal)==593
modules={}
incomplete=[]
for label in ("vendor_dlkm","system_dlkm"):
    for n,(rel,h) in sorted(source_paths[label].items()):
        path=D/"sources"/label/rel
        try:
            assert sha(path)==h
            required,magic,exports,note=collector.parse_module(path,True)
            assert not note
            assert parse_kmod(path,"--show-modversions")==required,("kmod import difference",n)
            assert parse_kmod(path,"--show-exports")==exports,("kmod export difference",n)
            raw=collector.get_elf_bytes(path)
            und=undefined(raw)
            del raw
            # module_layout is an extra modversion entry, not an ordinary reference.
            assert required and set(required)-{"module_layout"}<=set(und),("required not undefined",n,set(required)-{"module_layout"}-set(und))
            modules[n]={"source":label,"relative_path":rel,"sha256":h,"required":required,"exported":exports,
                        "undefined":und,"vermagic":magic}
        except Exception as e:
            incomplete.append({"name":n,"error":str(e)})
    print(label,"parsed",sum(x["source"]==label for x in modules.values()),"errors",len(incomplete),flush=True)
(D/"parse-errors-private.json").write_text(json.dumps(incomplete,indent=2)+"\n")
if incomplete:raise ValueError(f"incomplete module capture: {len(incomplete)} (private details retained)")
assert len(modules)==593
# Rehash each early-stage file independently before counting a duplicate as covered.
for n,(rel,h) in source_paths["vendor_boot"].items():
    assert sha(D/"sources/vendor_boot"/rel)==modules[n]["sha256"]==h
early=set(source_paths["vendor_boot"])
loaded={x.split()[0].replace("-","_") for x in (D/"boot-and-loaded.txt").read_text().splitlines()[2:] if x.strip()}
assert len(loaded)==570 and loaded<=modules.keys()
def loadlist(path):
    if not path.is_file():return set()
    return {collector.module_key(l.split("#",1)[0].split()[0])
            for l in path.read_text().splitlines() if l.split("#",1)[0].strip()}
boot=loadlist(D/"sources/vendor_boot/lib/modules/modules.load")
recovery=loadlist(D/"sources/vendor_boot/lib/modules/modules.load.recovery")
assert boot<=early and recovery<=early
assert len(boot)==123 and len(recovery)==399
def dependency_closure(seed,available):
    providers=defaultdict(set)
    for n in available:
        for s in modules[n]["exported"]:providers[s].add(n)
    todo=list(seed);seen=set();unresolved=set()
    while todo:
        n=todo.pop()
        if n in seen:continue
        seen.add(n)
        for s,c in modules[n]["required"].items():
            if s in before:continue
            names={x for x in providers.get(s,set()) if modules[x]["exported"][s]==c and x!=n}
            if len(names)==1:todo.extend(names)
            else:unresolved.add((n,s))
    return seen,unresolved
def check_set(selected,available,table):
    providers=defaultdict(list)
    for n in available:
        for s,c in modules[n]["exported"].items():providers[s].append((n,c))
    cnt=Counter();errors=[]
    for n in sorted(selected):
        for s,c in modules[n]["required"].items():
            if s in table:
                actual=table[s][0]
                status="matched_vmlinux" if actual==c else "crc_mismatch_vmlinux"
            else:
                cand=[(provider,crc) for provider,crc in providers.get(s,[]) if provider!=n]
                if not cand:status="missing_provider"
                elif len(cand)!=1:status="ambiguous_provider"
                else:status="matched_module" if cand[0][1]==c else "crc_mismatch_module"
            cnt[status]+=1
            if not status.startswith("matched_"):
                errors.append({"module":n,"symbol":s,"expected":c,"status":status})
    return dict(cnt),errors
def consumer_counts(target,selected):
    result={}
    for s in sorted(target):
        req=[n for n in selected if s in modules[n]["required"]]
        und=[n for n in selected if s in modules[n]["undefined"]]
        result[s]={"versioned_imports":len(req),"undefined_references":len(und),
                   "loaded_importers":len(set(req+und)&loaded),
                   "early_importers":len(set(req+und)&early)}
    return result
allnames=set(modules)
earlyclosure,unknown_early=dependency_closure(boot,early)
results={}; private={}
for label,selection,available in (("normal_unique",allnames,allnames),("vendor_boot_all",early,early),
                                  ("vendor_boot_normal_load_closure",earlyclosure,early),
                                  ("currently_loaded",loaded,allnames)):
    results[label]={};private[label]={}
    for build,table in (("baseline",before),("candidate",after)):
        count,errors=check_set(selection,available,table)
        results[label][build]={"counts":count,"nonmatching":len(errors),"modules":len(selection)}
        private[label][build]=errors
    assert private[label]["baseline"]==private[label]["candidate"],label
    print(label,results[label],flush=True)
    if label=="vendor_boot_normal_load_closure":
        print("first-stage dependency closure",len(earlyclosure),"unresolved",len(unknown_early),flush=True)
counts_changed=consumer_counts(changed,allnames)
counts_library=consumer_counts(library,allnames)
prefix_refs={s for m in modules.values() for s in (m["required"].keys()|m["undefined"].keys())
             if s.lower().startswith(("zstd_","zstd","fse_","huf_"))}
all_zstd_refs=consumer_counts(prefix_refs,allnames)
assert all(v["versioned_imports"]==v["undefined_references"]==0 for v in counts_changed.values())
print("changed export references",sum(v["versioned_imports"] for v in counts_changed.values()),sum(v["undefined_references"] for v in counts_changed.values()))
print("all ZSTD wrapper refs", {s:v for s,v in counts_library.items() if v["versioned_imports"] or v["undefined_references"]})
print("all ZSTD/FSE/HUF prefix refs",all_zstd_refs)
report={
 "schema":1,"status":"MEASURED_LIVE_MODULE_CONSUMER_COMPATIBILITY",
 "reference_run":47107506419,"baseline_symvers_sha256":sha(oldroot/"vmlinux.symvers"),
 "candidate_symvers_sha256":sha(newroot/"vmlinux.symvers"),"changed_kernel_exports":len(changed),
 "source_counts":{"vendor_dlkm":498,"system_dlkm":95,"vendor_boot":399,"init_boot":0,"odm":0,"odm_dlkm":0},
 "unique_binary_modules":len(modules),"boot_ramdisk_duplicate_matches":399,
 "currently_loaded_modules":len(loaded),"loaded_not_in_capture":0,
 "vendor_boot_normal_load_list":len(boot),"vendor_boot_recovery_load_list":len(recovery),
 "vendor_boot_normal_load_dependency_closure":len(earlyclosure),
 "vendor_boot_normal_load_unresolved_dependency_count":len(unknown_early),
 "independent_kmod_import_export_checks":len(modules),
 "undefined_symbol_table_checked":len(modules),"incomplete_module_count":len(incomplete),
 "all_import_comparison":results,
 "changed_symbol_consumers":counts_changed,"all_48_zstd_wrapper_consumers":counts_library,
 "all_zstd_fse_huf_symbol_references":all_zstd_refs,
 "limits":["Snapshot of current active firmware standard module roots and active vendor_boot/init_boot ramdisks.",
           "No inactive slot or arbitrary future/external modules examined.",
           "CRC and undefined symbol compatibility does not prove indirect behavior or boot safety.",
           "No phone modifications or module insertion."],
 "boot_tested":False}
(D/"module-audit-public.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
(D/"module-audit-private.json").write_text(json.dumps({"modules":modules,"nonmatching":private,
    "early_unresolved":sorted(unknown_early)},indent=2,sort_keys=True)+"\n")
print("LIVE_MODULE_AUDIT_COMPLETE",flush=True)
