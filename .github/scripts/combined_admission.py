#!/usr/bin/env python3
"""Combined R2: admit only the exact predicted composition of four reviewed changes.

This is a new compilation experiment, not evidence that the components interact
correctly. Control evidence is immutable; neither CRCs nor kernel data are edited.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from dependency_kmi_gate import config, symvers, diff, compare, finish, unique_evidence, REQUIRED_CONFIG
from dependency_btf_layout import snapshot
from lz4_r2 import LZ4_REQUIRED
from zstd_r2 import parse_source_manifest
from zstd_reviewed_admission import canonical, digest, type_records
from pinned_lz4_control import read_pin, verify_evidence, reference_record, raw_recipe_fingerprint, recipe_fingerprint

HERE=Path(__file__).resolve().parent
CONTRACT=HERE/'combined-r2-contract.json'
AUDIT=HERE/'combined-reviewed-consumers.json'
WORKFLOW=HERE.parents[1]/'.github/workflows/Build Kernel AOSP.yml'
PRIOR=HERE.parents[1]/'kmi/zstd-r2-20261203/live-consumers/module-audit-public.json'
PROFILE='combined-r2'
BRANCH='research/dependency-refresh-20261203'
RC_BRANCH='release-candidate/combined-r2-20261204'
APPROVED_BRANCHES={BRANCH,RC_BRANCH}
AUDIT_SHA256='1104b17e459826f4f30c3bf4e71035c0df62233e2e7051c433d7372cce2dd50c'
LAYOUTS={'LZ4HC_CCtx_internal','LZ4_streamHC_u','ZSTD_CCtx_s','ZSTD_DDict_s'}

def read_contract():
    c=json.loads(CONTRACT.read_text())
    if (c['schema'],c['profile'],c['export_count'],c['source_count'],c['layout_count'])!=(1,PROFILE,17453,45413,35):
        raise ValueError('unexpected combined contract identity')
    from zstd_reviewed_admission import read_review as read_zstd
    from lz4_reviewed_admission import read_review as read_lz4
    z,_=read_zstd();l,_=read_lz4()
    if set(z['changed_exports'])&set(l['changed_exports']) or c['changed_exports']!={**z['changed_exports'],**l['changed_exports']}:
        raise ValueError('combined CRC delta is not the disjoint reviewed union')
    if set(c['layout_delta_names'])!=LAYOUTS or len(c['source_delta'])!=38:
        raise ValueError('unexpected combined scope')
    transition=c['vpnhide_transition']
    if (transition['old_revision'],transition['new_revision'],transition['source_path'],
        transition['version_code_before'],transition['version_code_after']) != (
        'e10c7fbed1c854fcc054626c88003195206ccea8','e7e217c4dae75d567c1097d3dcee69ec0c37c0e8',
        'security/vpnhide/vpnhide_uapi.h',30001,30100):
        raise ValueError('unexpected VPNHide transition')
    if transition['source_sha256'] != c['source_delta'][transition['source_path']] or set(transition['identity_files_sha256'])!={'source-revisions.txt','vpnhide-backend-revision.txt'}:
        raise ValueError('unexpected VPNHide source/provenance scope')
    if c['control_artifact']!=read_pin()['artifact_id'] or c['control_archive_sha256']!=read_pin()['archive_sha256']:
        raise ValueError('combined control pin mismatch')
    if c['consumer_sha256']!=AUDIT_SHA256 or digest(AUDIT)!=AUDIT_SHA256:
        raise ValueError('combined predicted consumer report changed')
    return c,json.loads(AUDIT.read_text())

def recipe_checks(c):
    checks={'combined_exact_raw_recipe':raw_recipe_fingerprint(WORKFLOW.read_text())==c['raw_recipe_sha256'],
            'combined_legacy_recipe_unchanged':recipe_fingerprint(WORKFLOW.read_text())==c['legacy_recipe_sha256']}
    for lib in ('lz4','zstd'):
        checks[lib+'_review_contract_pinned']=digest(HERE/f'{lib}-reviewed-delta.json')==c['review_contract_sha256'][lib]
        checks[lib+'_port_contract_pinned']=digest(HERE/f'{lib}-r2-contract.json')==c['port_contract_sha256'][lib]
    return checks

def consumer_checks(c,audit):
    prior=json.loads(PRIOR.read_text())
    groups=audit['all_import_comparison']
    refs=audit['all_67_library_export_consumers']
    exports=set(c['objects']['lz4']['object_crc'])|set(c['objects']['zstd']['object_crc'])
    zero={'versioned_imports':0,'undefined_references':0,'loaded_importers':0,'early_importers':0}
    return {
        'predicted_consumer_evidence_bound':(
            audit['prediction_only'] is True and audit['snapshot_refreshed'] is False
            and audit['status']=='PREDICTED_COMBINED_SNAPSHOT_CONSUMER_COMPATIBILITY'
            and audit['prior_audit_sha256']==digest(PRIOR)
            and audit['baseline_symvers_sha256']==read_pin()['evidence_sha256']['vmlinux.symvers']
            and audit['candidate_symvers_sha256']==c['predicted_consumer_table_sha256']),
        'predicted_all_imports_match':(
            audit['coverage']['unique_binary_modules']==593 and audit['coverage']['actual_import_count']==34360
            and audit['coverage']['boot_ramdisk_duplicate_matches']==399
            and audit['coverage']['vendor_boot_normal_load_dependency_closure']==125
            and audit['coverage']['incomplete_module_count']==0 and groups==prior['all_import_comparison']
            and all(row['nonmatching']==0 for group in groups.values() for row in group.values())),
        'predicted_no_direct_library_imports':(
            len(exports)==67 and set(refs)==exports and all(row==zero for row in refs.values())
            and audit['changed_symbol_consumers']=={k:refs[k] for k in c['changed_exports']}
            and audit['all_library_prefix_references']=={}),
    }

def linked_checks(c,old,new,oldcfg,newcfg):
    return {'combined_exact_export_count':len(old)==len(new)==c['export_count'],
        'combined_exact_crc_pairs':diff(old,new)==c['changed_exports'],
        'combined_exact_linked_tables':canonical(old)==c['old_table_sha256'] and canonical(new)==c['expected_table_sha256'],
        'combined_exact_compiler_config_delta':diff(oldcfg,newcfg)==c['config_delta'],
        'combined_exact_config':canonical(newcfg)==c['expected_config_sha256']
            and all(newcfg.get(k)==v for k,v in REQUIRED_CONFIG.items())
            and newcfg.get('CONFIG_STREAM_PARSER') not in ('y','m')}

def config_check(c,path):
    return (canonical(config(path))==c['expected_config_sha256']
            and digest(path)==c['expected_config_raw_sha256'])

def source_checks(c,a,b):
    old,new=[parse_source_manifest(p/'source-files.sha256') for p in (a,b)]
    return {'combined_exact_source_delta':diff(old,new)==c['source_delta'],
        'combined_exact_source_manifests':len(new)==c['source_count'] and canonical(old)==c['old_source_sha256'] and canonical(new)==c['expected_source_sha256'],
        'combined_exact_library_port_and_caller_evidence':all(digest(b/k)==v for k,v in c['candidate_file_sha256'].items())}

def tool_checks(c,a,b,head,ecs_binary=None,branch=BRANCH):
    if branch not in APPROVED_BRANCHES:
        raise ValueError('unreviewed combined workflow branch')
    if not re.fullmatch(r'[0-9a-f]{40}',head):
        raise ValueError('exact workflow head is required for ECS version evidence')
    version=(b/'ccache-version.txt').read_text().splitlines(keepends=True)
    fields=(b/'ccache-binary.sha256').read_text().split()
    identity_ok=(len(fields)==2 and re.fullmatch(r'[a-f0-9]{64}',fields[0]) is not None and fields[1]=='/usr/local/bin/ccache')
    checks={
        'combined_shared_source_tool_fingerprints':all(digest(a/k)==digest(b/k)==v for k,v in c['shared_file_sha256'].items()),
        'combined_exact_vpnhide_transition':all(
            [digest(a/k),digest(b/k)]==v for k,v in c['vpnhide_transition']['identity_files_sha256'].items())
            and (b/'vpnhide-backend-revision.txt').read_text().strip()==c['vpnhide_transition']['new_revision'],
        'combined_exact_clang_binaries_and_version':all(digest(b/k)==v for k,v in c['clang_file_sha256'].items()),
        'combined_exact_ecs_source_and_invocation':(
            (b/'ccache-source-revision.txt').read_text().strip()==c['ecs_source_commit']
            and (b/'compiler-invocation.txt').read_text().strip()=='/usr/local/bin/ccache clang'),
        'combined_ecs_version_and_features':bool(version) and version[0]==f'ccache version {branch}.{head[:8]}\n'
            and hashlib.sha256(''.join(version[1:]).encode()).hexdigest()==c['ecs_version_tail_sha256'],
        'combined_ecs_binary_hash_recorded':identity_ok,
    }
    if ecs_binary is not None:
        checks['combined_ecs_binary_hash_recorded']=identity_ok and digest(ecs_binary)==fields[0]
    return checks,fields[0] if identity_ok else None

def host_checks(c,b):
    host=json.loads((b/'lz4-host-tests.json').read_text())
    stack=host.pop('max_static_or_bounded_host_stack_frame')
    return {'combined_lz4_host_semantics':canonical(host)==c['lz4_host_semantic_sha256']
            and set(stack)=={'baseline','candidate'} and all(type(v) is int and 0<v<=8192 for v in stack.values())}

def preflight_checks(c,audit,a,b,head,ecs_binary=None,branch=BRANCH):
    checks=recipe_checks(c)
    checks.update(consumer_checks(c,audit))
    checks.update(source_checks(c,a,b))
    tool,sha=tool_checks(c,a,b,head,ecs_binary,branch)
    checks.update(tool);checks.update(host_checks(c,b))
    return checks,sha

def preflight(a,b,head,ecs_binary,branch=BRANCH):
    c,audit=read_contract()
    verify_evidence(a,read_pin())
    checks,sha=preflight_checks(c,audit,a,b,head,ecs_binary,branch)
    report={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'head_sha':head,
            'control_reference':reference_record(),'ecs_binary_sha256':sha}
    (b/'combined-preflight.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('COMBINED_PREFLIGHT',report['status'],len(checks),'failed',[k for k,v in checks.items() if not v])
    return 0 if all(checks.values()) else 1

def layout_checks(c,old,new):
    return {'combined_exact_btf_delta_names':set(diff(old['layouts'],new['layouts']))==set(c['layout_delta_names']),
            'combined_exact_btf_layouts':(
                len(old['layouts'])==len(new['layouts'])==c['layout_count']
                and canonical(old['layouts'])==c['old_layout_sha256']
                and canonical(new['layouts'])==c['expected_layout_sha256']
                and old['missing_required']==new['missing_required']==[]
                and old['missing_optional']==new['missing_optional']==c['missing_optional']
                and old['multiple_definitions']==new['multiple_definitions']==c['multiple_definitions'])}

def object_checks(c,b,table):
    checks={}
    for lib,e in c['objects'].items():
        p=b/f'{lib}-kmi';obj=json.loads((p/'linked-report.json').read_text())
        observed={};counts={}
        for stem,h in e['symtypes_sha256'].items():
            rows=re.findall(r'^#SYMVER\s+(\S+)\s+(0x[0-9a-fA-F]+)\s*$',(p/f'.{stem}.o.cmd').read_text(),re.M)
            counts[stem]=len(rows)
            for name,v in rows:
                if name in observed or int(v,16)>0xffffffff:raise ValueError('duplicate/invalid object CRC')
                observed[name]=f'0x{int(v,16):08x}'
            checks[lib+'_exact_genksyms_'+stem]=canonical(type_records(p/f'{stem}.symtypes'))==h
        checks[lib+'_exact_object_and_linked_CRCs']=(
            obj['status']=='PASS' and not obj['linked_mismatches']
            and observed==obj['object_crc']==e['object_crc']
            and counts==obj['object_export_counts']==e['object_export_counts']
            and all(table.get(n,[None])[0]==v for n,v in observed.items()))
    return checks

def historical(ref,candidate,out):
    c,audit=read_contract()
    old,new=symvers(ref/'kout/vmlinux.symvers'),symvers(candidate/'vmlinux.symvers')
    oldcfg,newcfg=config(ref/'kout/.config'),config(candidate/'.config')
    from dependency_kmi_gate import REFERENCE_SYMVERS,REFERENCE_CONFIG,REFERENCE_BACKEND,REFERENCE_RUN
    checks={'reference_symvers_hash':digest(ref/'kout/vmlinux.symvers')==REFERENCE_SYMVERS,
        'reference_config_hash':digest(ref/'kout/.config')==REFERENCE_CONFIG,
        'reference_backend':(ref/'vpnhide-backend-revision.txt').read_text().strip()==REFERENCE_BACKEND,
        'combined_exact_config_bytes':config_check(c,candidate/'.config')}
    checks.update(recipe_checks(c));checks.update(consumer_checks(c,audit))
    checks.update(linked_checks(c,old,new,oldcfg,newcfg))
    return finish(out/'historical-report.json',{'status':'PASS' if all(checks.values()) else 'FAIL',
        'profile':PROFILE,'reference_run':REFERENCE_RUN,'reference_checks':checks,
        'comparison':compare(old,new,oldcfg,newcfg,PROFILE),'admission':'PREDICTED_COMBINED_DELTA_PENDING_PAIRED',
        'strict_identical':False,'boot_tested':False,'flash_authorized':False})

def paired(root,out,head,branch=BRANCH):
    c,audit=read_contract()
    a,b=unique_evidence(root,'control'),unique_evidence(root,PROFILE)
    verify_evidence(a,read_pin())
    checks,sha=preflight_checks(c,audit,a,b,head,branch=branch)
    recorded=json.loads((b/'combined-preflight.json').read_text())
    checks['combined_preflight_reproduced']=(recorded=={
        'status':'PASS','checks':checks.copy(),'head_sha':head,
        'control_reference':reference_record(),'ecs_binary_sha256':sha})
    old,new=[symvers(p/'vmlinux.symvers') for p in (a,b)]
    cfg0,cfg1=[config(p/'effective.config') for p in (a,b)]
    checks.update(linked_checks(c,old,new,cfg0,cfg1))
    checks['combined_exact_config_bytes']=config_check(c,b/'effective.config')
    checks['combined_historical_gate_pass']=json.loads((b/'historical-report.json').read_text())['status']=='PASS'
    la,lb=[json.loads((p/'btf-layouts.json').read_text()) for p in (a,b)]
    # Independently re-parse actual BTF bytes rather than trust the JSON.
    for label,p,layout in (('control',a,la),('candidate',b,lb)):
        checks[label+'_actual_BTF_matches_report']=snapshot((p/'vmlinux.btf').read_bytes(),LZ4_REQUIRED)==layout
    checks.update(layout_checks(c,la,lb));checks.update(object_checks(c,b,new))
    return finish(out,{'status':'PASS' if all(checks.values()) else 'FAIL',
        'profile':PROFILE,'admission':'EXACT_COMBINED_DELTA','checks':checks,
        'control_reference':reference_record(),'source_runs':c['source_runs'],
        'comparison':compare(old,new,cfg0,cfg1,PROFILE),
        'source_delta':diff(parse_source_manifest(a/'source-files.sha256'),parse_source_manifest(b/'source-files.sha256')),
        'layout_delta':diff(la['layouts'],lb['layouts']),
        'ecs_binary_sha256':sha,'ecs_previous_reference_sha256':c['old_ecs_binary_reference_sha256'],
        'strict_identical_exports_and_config':False,'strict_identical_selected_btf':False,
        'consumer_snapshot_refreshed':False,'boot_tested':False,'flash_authorized':False,
        'scope':'exact predicted composition of independent reviewed ABI and source changes; not runtime or bit-identical Image proof'})

if __name__=='__main__':
    action,*args=sys.argv[1:]
    if action=='config':
        c,_=read_contract()
        if not config_check(c,Path(args[0])):raise ValueError('combined effective config differs from reviewed Clang config')
        print('COMBINED_EFFECTIVE_CONFIG_PASS')
    elif action=='preflight':
        sys.exit(preflight(*map(Path,args),os.environ['GITHUB_SHA'],Path('/usr/local/bin/ccache'),os.environ['GITHUB_REF_NAME']))
    else:raise SystemExit('usage: combined_admission.py config CONFIG | preflight CONTROL CANDIDATE')
