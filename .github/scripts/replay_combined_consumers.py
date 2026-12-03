#!/usr/bin/env python3
"""Compare previously audited private firmware snapshot against the predicted combined export table.

Only aggregate counts and public reference hashes are emitted. This does not
read a live phone, discover new firmware, load modules, or authorize a boot.
"""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import sys

from dependency_kmi_gate import symvers, diff
from lz4_r2 import contract
from zstd_r2 import read_contract as zstd_contract

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def key(path):
    name=Path(path).name
    for suffix in ('.ko.gz','.ko.xz','.ko.zst','.ko'):
        if name.endswith(suffix):
            return name[:-len(suffix)].replace('-','_')
    return name.replace('-', '_')

def audit(snapshot, prior_path, control, candidate):
    prior=json.loads(prior_path.read_text())
    assert digest(prior_path)=='7441b9ccef1976774df292db02e4b0ead6112ca7232c3513d168ce5468ac134c'
    private=json.loads((snapshot/'module-audit-private.json').read_text())
    modules=private['modules']
    assert len(modules)==593 and not private['early_unresolved']
    assert all(not errors for group in private['nonmatching'].values() for errors in group.values())
    files=json.loads((snapshot/'file-hashes-private.json').read_text())
    sources={label:{n:(rel,h) for rel,n,h in rows} for label,rows in files.items()}
    assert set(sources)=={'vendor_dlkm','system_dlkm','vendor_boot'}
    normal={**sources['system_dlkm'],**sources['vendor_dlkm']}
    early=set(sources['vendor_boot'])
    names=set(modules)
    assert len(sources['system_dlkm'])==95 and len(sources['vendor_dlkm'])==498 and len(normal)==593
    assert names==normal.keys() and len(early)==399
    assert all(modules[n]['sha256']==h for n,(rel,h) in normal.items())
    assert all(modules[n]['sha256']==h for n,(rel,h) in sources['vendor_boot'].items())
    assert sum(len(m['required']) for m in modules.values())==34360
    assert sum(len(m['undefined']) for m in modules.values())==33767
    assert all(set(m['undefined'])<=m['required'].keys() for m in modules.values())
    loaded={x.split()[0].replace('-','_') for x in (snapshot/'boot-and-loaded.txt').read_text().splitlines()[2:] if x.strip()}
    assert len(loaded)==570 and loaded<=names
    def loadlist(rel):
        return {key(l.split('#',1)[0].split()[0]) for l in (snapshot/rel).read_text().splitlines() if l.split('#',1)[0].strip()}
    boot=loadlist('sources/vendor_boot/lib/modules/modules.load')
    recovery=loadlist('sources/vendor_boot/lib/modules/modules.load.recovery')
    assert len(boot)==123 and recovery==early and boot<=early
    old,new=[symvers(p) for p in (control,candidate)]
    assert len(old)==len(new)==17453
    assert digest(control)==prior['baseline_symvers_sha256']
    changed=diff(old,new)
    expected=json.loads(Path(__file__).with_name('combined-r2-contract.json').read_text())['changed_exports']
    assert changed==expected and len(changed)==16
    exports=set().union(*map(set,contract()['exports'].values()))
    exports |= set().union(*map(set,zstd_contract()['wrapper_exports'].values()))
    assert len(exports)==67 and exports<=old.keys() and exports<=new.keys()
    def providers(available):
        p=defaultdict(list)
        for n in available:
            for s,c in modules[n]['exported'].items():p[s].append((n,c))
        return p
    ep=providers(early)
    def closure(table):
        seen=set();todo=list(boot)
        while todo:
            n=todo.pop()
            if n in seen:continue
            seen.add(n)
            for s,c in modules[n]['required'].items():
                if s in table:
                    assert table[s][0]==c
                    continue
                choices=[x for x,v in ep[s] if x!=n and v==c]
                assert len(choices)==1
                todo.extend(choices)
        return seen
    first=closure(old)
    assert first==closure(new) and len(first)==125
    groups={}
    for label,selected,available in (
        ('normal_unique',names,names),('vendor_boot_all',early,early),
        ('vendor_boot_normal_load_closure',first,early),('currently_loaded',loaded,names)):
        pp=providers(available)
        groups[label]={}
        for build,table in (('baseline',old),('candidate',new)):
            counts=Counter()
            for n in selected:
                for s,c in modules[n]['required'].items():
                    if s in table:
                        assert table[s][0]==c,(label,build,'vmlinux CRC mismatch')
                        counts['matched_vmlinux']+=1
                    else:
                        choices=[v for x,v in pp[s] if x!=n]
                        assert choices==[c],(label,build,'module provider mismatch')
                        counts['matched_module']+=1
            groups[label][build]={'counts':dict(counts),'nonmatching':0,'modules':len(selected)}
    assert groups==prior['all_import_comparison']
    def consumers(s):
        req={n for n in names if s in modules[n]['required']}
        und={n for n in names if s in modules[n]['undefined']}
        return {'versioned_imports':len(req),'undefined_references':len(und),
                'early_importers':len((req|und)&early),'loaded_importers':len((req|und)&loaded)}
    prefix={s for m in modules.values() for s in m['required'].keys()|m['undefined'].keys() if s.lower().startswith(('lz4','zstd','fse_','huf_'))}
    assert not prefix
    all_wrappers={s:consumers(s) for s in sorted(exports)}
    assert all(not any(row.values()) for row in all_wrappers.values())
    coverage_keys=('source_counts','unique_binary_modules','boot_ramdisk_duplicate_matches',
        'currently_loaded_modules','loaded_not_in_capture','vendor_boot_normal_load_list',
        'vendor_boot_recovery_load_list','vendor_boot_normal_load_dependency_closure',
        'vendor_boot_normal_load_unresolved_dependency_count','independent_kmod_import_export_checks',
        'undefined_symbol_table_checked','incomplete_module_count','actual_import_count',
        'undefined_symbol_entries','unversioned_undefined_symbol_entries',
        'same_boot_id_and_active_slot_through_capture','exact_filesystem_inventory_matches_archive',
        'nonregular_module_members')
    return {'schema':1,'status':'PREDICTED_COMBINED_SNAPSHOT_CONSUMER_COMPATIBILITY',
        'reference_run':47185917933,'prediction_only':True,'prior_audit_sha256':digest(prior_path),
        'baseline_symvers_sha256':digest(control),
        'candidate_symvers_sha256':digest(candidate),
        'snapshot_refreshed':False,'snapshot_date':'2026-12-03',
        'coverage':{k:prior[k] for k in coverage_keys},
        'all_import_comparison':groups,'all_67_library_export_consumers':all_wrappers,
        'changed_symbol_consumers':{k:all_wrappers[k] for k in sorted(changed)},
        'all_library_prefix_references':{},'boot_tested':False,'flash_authorized':False}

if __name__=='__main__':
    a,p,c,n,out=map(Path,sys.argv[1:])
    report=audit(a,p,c,n)
    out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('PREDICTED_COMBINED_CONSUMER_REPLAY_PASS',report['coverage']['actual_import_count'],report['coverage']['unique_binary_modules'])
    for k,v in report['all_import_comparison'].items():print(k,v['candidate'])
