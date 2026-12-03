#!/usr/bin/env python3
"""Independent LZ4 source preparation and strict evidence gates, no deploy step."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from lz4_port_adapter import generate
from zstd_r2 import parse_source_manifest, require

HERE=Path(__file__).resolve().parent
CONTRACT=HERE/'lz4-r2-contract.json'
REMOVED_INTERNAL=re.compile(rb'\b(?:LZ4HC_searchExtDict|LZ4_loadDict_internal)\b')
PRIVATE_STATE=re.compile(rb'\b(?:LZ4HC_CCtx_internal|LZ4_stream_t_internal|LZ4_streamDecode_t_internal|internal_donotuse)\b')
LZ4_REQUIRED={'LZ4_stream_u','LZ4_streamHC_u','LZ4_streamDecode_u','LZ4_stream_t_internal','LZ4HC_CCtx_internal'}

def sha(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'not an ordinary source file: {path}')
    return hashlib.sha256(path.read_bytes()).hexdigest()

def contract():
    c=json.loads(CONTRACT.read_text())
    assert c['schema']==1 and c['upstream_commit']=='aa4647fad575d01a874aaaadcdbe8e6a40e072f5'
    assert len(c['baseline'])==12 and c['baseline'].keys()==c['candidate'].keys()
    assert {k for k in c['baseline'] if c['baseline'][k]!=c['candidate'][k]}==set(c['changed_paths'])=={'lib/lz4/'+x for x in ('lz4.c','lz4.h','lz4hc.c','lz4hc.h')}
    assert sum(map(len,c['exports'].values()))==19
    return c

def inventory(root,c):
    found={f.relative_to(root).as_posix() for f in (root/'lib/lz4').rglob('*') if f.is_file() or f.is_symlink()}
    expected={k for k in c['baseline'] if k.startswith('lib/lz4/')}
    assert found==expected,(found-expected,expected-found)
    return {k:sha(root/k) for k in sorted(c['baseline'])}

def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def scan(kernel):
    hits=[]
    callers={}
    api=re.compile(rb'\b(?:LZ4_[A-Za-z0-9_]+|LZ4HC_[A-Za-z0-9_]+)\b')
    for base,dirs,names in os.walk(kernel,followlinks=False):
        dirs[:]=[d for d in dirs if d not in ('.git','.hg','.svn') and (Path(base)/d).relative_to(kernel).as_posix()!='lib/lz4']
        for name in names:
            p=Path(base)/name
            if p.suffix not in ('.c','.h','.S') or p.is_symlink():continue
            data=p.read_bytes()
            rel=p.relative_to(kernel).as_posix()
            for match in REMOVED_INTERNAL.finditer(data):
                hits.append([rel,data.count(b'\n',0,match.start())+1,match.group().decode()])
            # Record private-state references for review, excluding comments and
            # declarations in the unchanged kernel wrapper itself.
            for match in PRIVATE_STATE.finditer(data):
                if rel=='include/linux/lz4.h':continue
                if match.group()!=b'internal_donotuse' or b'LZ4' in data:
                    hits.append([rel,data.count(b'\n',0,match.start())+1,match.group().decode()])
            names_used=sorted(set(x.decode() for x in api.findall(data)))
            if names_used:callers[rel]=names_used
    return hits,callers

def host_headers(root):
    # Test-only stand-ins. They are never placed in the kernel tree.
    headers={
      'linux/types.h':'#ifndef HOST_LINUX_TYPES\n#define HOST_LINUX_TYPES\n#include <stdint.h>\n#include <stddef.h>\n#include <stdbool.h>\n#include <sys/types.h>\ntypedef uint8_t u8;\ntypedef uint16_t u16;\ntypedef uint32_t u32;\ntypedef uint64_t u64;\n#endif\n',
      'linux/compiler.h':'#ifndef HOST_LINUX_COMPILER\n#define HOST_LINUX_COMPILER\n#define likely(x) __builtin_expect(!!(x),1)\n#define unlikely(x) __builtin_expect(!!(x),0)\n#define asmlinkage\n#define __read_mostly\nstruct task_struct;\nstatic inline struct task_struct *get_current(void) { return (struct task_struct *)0; }\n#define current get_current()\n#define noinline __attribute__((__noinline__))\n#endif\n',
      'linux/errno.h':'#include_next <linux/errno.h>\n',
      'linux/export.h':'#define EXPORT_SYMBOL(s)\n',
      'linux/limits.h':'#include <limits.h>\n',
      'linux/slab.h':'#ifndef HOST_LINUX_SLAB\n#define HOST_LINUX_SLAB\n#include <stdlib.h>\n#define GFP_KERNEL 0\nvoid *host_kzalloc(size_t n);\nvoid host_kfree(void *p);\n#define kzalloc(n,flags) host_kzalloc(n)\n#define kfree(p) host_kfree(p)\n#endif\n',
      'linux/string.h':'#include <string.h>\n#include <errno.h>\n',
      'asm/simd.h':'#pragma once\n'}
    for rel,data in headers.items():
        p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data)

def run_host(old,new,work,evidence):
    hdr=work/'host-headers';host_headers(hdr)
    libs=[];max_stack={}
    with (evidence/'lz4-host-build.log').open('w') as log:
        for label,root in [('baseline',old),('candidate',new)]:
            out=work/('host-'+label);out.mkdir()
            objs=[]
            for stem in ('lz4','lz4hc'):
                obj=out/(stem+'.o')
                cmd=['gcc','-O2','-g','-fPIC','-fstack-usage','-DLZ4_FREESTANDING=1','-DLZ4_FAST_DEC_LOOP=1','-Werror=implicit-function-declaration','-Werror=incompatible-pointer-types','-Werror=frame-larger-than=8192','-Werror=attributes','-Werror=strict-prototypes','-I'+str(hdr),'-c',str(root/'lib/lz4'/f'{stem}.c'),'-o',str(obj)]
                subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT);objs.append(obj)
            vals=[]
            for p in out.glob('*.su'):
                for line in p.read_text().splitlines():
                    _,num,kind=line.rsplit('\t',2)
                    assert kind=='static' or kind=='dynamic,bounded',line
                    vals.append(int(num))
            assert vals and max(vals)<=8192
            max_stack[label]=max(vals)
            lib=out/'liblz4kernel.so'
            subprocess.run(['gcc','-shared','-fPIC','-Wl,-Bsymbolic','-Wl,--no-undefined',str(HERE/'lz4_host_alloc.c'),*map(str,objs),'-o',str(lib)],check=True,stdout=log,stderr=subprocess.STDOUT)
            libs.append(lib)
    tests=json.loads(subprocess.check_output([sys.executable,str(HERE/'test_lz4_port.py'),*map(str,libs)],text=True))
    assert tests['status']=='PASS'
    tests['max_static_or_bounded_host_stack_frame']=max_stack
    tests['kernel_macro_collision_stubs']=['current','noinline']
    dump(evidence/'lz4-host-tests.json',tests)
    return tests

def prepare(kernel,upstream,work,evidence):
    c=contract()
    require(inventory(kernel,c),c['baseline'],'LZ4 old sources including assembly')
    require({k:sha(upstream/'lib'/k) for k in c['upstream']},c['upstream'],'LZ4 exact upstream input')
    assert subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()==c['upstream_commit']
    evidence.mkdir(parents=True,exist_ok=True)
    work.mkdir(parents=True,exist_ok=False)
    hits,callers=scan(kernel)
    dump(evidence/'lz4-callers.json',{'unreviewed_internal_state_or_removed_helper_hits':hits,'api_references':callers})
    if hits:raise ValueError('unreviewed LZ4 internal state or removed helper source references')
    staged=work/'candidate'
    for k in c['baseline']:
        dest=staged/k;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(kernel/k,dest)
    for n,t in generate(kernel/'lib/lz4',upstream/'lib').items():
        (staged/'lib/lz4'/n).write_text(t)
    require(inventory(staged,c),c['candidate'],'LZ4 adapted source')
    tests=run_host(kernel,staged,work,evidence)
    assert tests['status']=='PASS'
    for k in c['changed_paths']:
        dest=kernel/k
        assert not dest.is_symlink() and dest.resolve().is_relative_to(kernel.resolve())
        shutil.copyfile(staged/k,dest)
    require(inventory(kernel,c),c['candidate'],'LZ4 applied source')
    dump(evidence/'lz4-port.json',{'status':'APPLIED_FOR_RESEARCH','upstream_commit':c['upstream_commit'],'host_tests_passed':True,'changed_paths':c['changed_paths'],'unreviewed_internal_state_or_removed_helper_hits':[]})

def record(kernel,evidence,profile):
    c=contract();actual=inventory(kernel,c)
    require(actual,c['candidate' if profile=='lz4-1111' else 'baseline'],'LZ4 recorded exact sources')
    dump(evidence/'lz4-source.json',actual)

def paired_source_checks(a,b):
    c=contract()
    old,new=[parse_source_manifest(p/'source-files.sha256') for p in (a,b)]
    delta={k:[old.get(k),new.get(k)] for k in sorted(old.keys()|new.keys()) if old.get(k)!=new.get(k)}
    report=json.loads((b/'lz4-port.json').read_text())
    tests=json.loads((b/'lz4-host-tests.json').read_text())
    checks={
      'lz4_exact_sources_including_assembly':json.loads((a/'lz4-source.json').read_text())==c['baseline'] and json.loads((b/'lz4-source.json').read_text())==c['candidate'],
      'only_four_reviewed_lz4_source_files_changed':set(delta)==set(c['changed_paths']) and all(delta[k]==[c['baseline'][k],c['candidate'][k]] for k in delta),
      'lz4_preflight_and_host_tests_passed':report=={'status':'APPLIED_FOR_RESEARCH','upstream_commit':c['upstream_commit'],'host_tests_passed':True,'changed_paths':c['changed_paths'],'unreviewed_internal_state_or_removed_helper_hits':[]} and tests['status']=='PASS' and tests.get('kernel_macro_collision_stubs')==['current','noinline'],
    }
    return checks,delta

def linked(evidence,symvers):
    from dependency_kmi_gate import symvers as parse
    table=parse(symvers);observed={};counts={}
    for stem,names in contract()['exports'].items():
        rows=re.findall(r'^#SYMVER\s+(\S+)\s+(0x[0-9a-fA-F]+)\s*$',(evidence/f'.{stem}.o.cmd').read_text(),re.M)
        assert sorted(n for n,v in rows)==names and (evidence/f'{stem}.symtypes').stat().st_size>0,stem
        counts[stem]=len(rows)
        for n,v in rows:
            assert n not in observed
            observed[n]=f'0x{int(v,16):08x}'
    assert len(observed)==19
    mismatches={n:[v,table.get(n,[None])[0]] for n,v in observed.items() if table.get(n,[None])[0]!=v}
    dump(evidence/'linked-report.json',{'status':'FAIL' if mismatches else 'PASS','object_export_counts':counts,'object_crc':observed,'linked_mismatches':mismatches})
    return 1 if mismatches else 0

if __name__=='__main__':
    action,*args=sys.argv[1:]
    if action=='prepare':prepare(*map(Path,args))
    elif action=='record':record(Path(args[0]),Path(args[1]),args[2])
    elif action=='linked':sys.exit(linked(*map(Path,args)))
    else:raise SystemExit('unknown action')
