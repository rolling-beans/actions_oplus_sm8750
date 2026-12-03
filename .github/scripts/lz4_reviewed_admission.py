#!/usr/bin/env python3
"""Exact reviewed LZ4 1.11.1 ABI delta, bound to archived source/tool/consumer evidence.

Never rewrite CRCs, permit a blanket symbol prefix, or claim runtime safety.
The strict comparison remains visible in the report.
"""
import json
from pathlib import Path
import re
from zstd_reviewed_admission import canonical, digest, type_records, COHORTS
from pinned_lz4_control import recipe_fingerprint
from lz4_r2 import contract as port_contract

HERE=Path(__file__).resolve().parent
CONTRACT=HERE/'lz4-reviewed-delta.json'
AUDIT=HERE/'lz4-reviewed-consumers.json'
PRIOR_AUDIT=HERE.parents[1]/'kmi/zstd-r2-20261203/live-consumers/module-audit-public.json'
WORKFLOW=HERE.parents[1]/'.github/workflows/Build Kernel AOSP.yml'
REVIEW_RUN=47185917933
AUDIT_SHA256='9851c4ed52fef470050e9a9ab434a3c19cf8d53493be3efc6c2cf4bf6271e7ef'
PRIOR_AUDIT_SHA256='7441b9ccef1976774df292db02e4b0ead6112ca7232c3513d168ce5468ac134c'
CRC_PAIRS={
 'LZ4_compress_HC_continue':('0x817590ab','0xf1e19247'),
 'LZ4_loadDictHC':('0xd2afc8f7','0x5bc8d85e'),
 'LZ4_saveDictHC':('0xa3a1312e','0xb3f4c597'),
}
LAYOUT_NAMES={'LZ4HC_CCtx_internal','LZ4_streamHC_u'}
STEMS=('lz4','lz4hc')

def read_review():
    c=json.loads(CONTRACT.read_text())
    if (c['schema'],c['profile'],c['review_run'],c['export_count'])!=(1,'lz4-1111',REVIEW_RUN,17453):
        raise ValueError('unexpected LZ4 review identity')
    expected={k:[[a,'vmlinux','EXPORT_SYMBOL'],[b,'vmlinux','EXPORT_SYMBOL']] for k,(a,b) in CRC_PAIRS.items()}
    if c['changed_exports']!=expected or set(c['layout_delta_names'])!=LAYOUT_NAMES:
        raise ValueError('unexpected LZ4 reviewed scope')
    if c['lz4_commit']!='aa4647fad575d01a874aaaadcdbe8e6a40e072f5':
        raise ValueError('unexpected LZ4 revision')
    if c['audit_sha256']!=AUDIT_SHA256 or digest(AUDIT)!=AUDIT_SHA256:
        raise ValueError('LZ4 consumer replay report changed or missing')
    if c['prior_audit_sha256']!=PRIOR_AUDIT_SHA256 or digest(PRIOR_AUDIT)!=PRIOR_AUDIT_SHA256:
        raise ValueError('original firmware snapshot report changed or missing')
    return c,json.loads(AUDIT.read_text())

def consumer_checks(c,audit):
    p=audit['coverage']
    groups=audit['all_import_comparison']
    checks={
        'lz4_review_consumer_identity': (
            audit['schema']==1 and audit['status']=='REPLAYED_SNAPSHOT_CONSUMER_COMPATIBILITY'
            and audit['reference_run']==c['review_run']
            and audit['prior_audit_sha256']==PRIOR_AUDIT_SHA256
            and audit['snapshot_date']=='2026-12-03' and audit['snapshot_refreshed'] is False
            and audit['boot_tested'] is False and audit['flash_authorized'] is False),
        'lz4_review_consumer_exact_tables': (
            audit['baseline_symvers_sha256']==c['control']['linked_raw_reference_sha256']
            and audit['candidate_symvers_sha256']==c['candidate']['linked_raw_reference_sha256']),
        'lz4_review_consumer_coverage': (
            p['source_counts']=={'vendor_dlkm':498,'system_dlkm':95,'vendor_boot':399,'init_boot':0,'odm':0,'odm_dlkm':0}
            and p['unique_binary_modules']==593 and p['boot_ramdisk_duplicate_matches']==399
            and p['currently_loaded_modules']==570 and p['loaded_not_in_capture']==0
            and p['vendor_boot_normal_load_list']==123 and p['vendor_boot_recovery_load_list']==399
            and p['vendor_boot_normal_load_dependency_closure']==125
            and p['vendor_boot_normal_load_unresolved_dependency_count']==0
            and p['same_boot_id_and_active_slot_through_capture'] is True
            and p['exact_filesystem_inventory_matches_archive'] is True
            and p['nonregular_module_members']==0),
        'lz4_review_consumer_parse_coverage': (
            p['independent_kmod_import_export_checks']==p['undefined_symbol_table_checked']==593
            and p['incomplete_module_count']==0 and p['actual_import_count']==34360
            and p['undefined_symbol_entries']==33767 and p['unversioned_undefined_symbol_entries']==0),
        'lz4_review_all_imports_match': set(groups)==set(COHORTS) and all(
            set(groups[group])=={'baseline','candidate'} and all(
                row['modules']==n and row['nonmatching']==0
                and row['counts']=={'matched_vmlinux':kern,'matched_module':mod}
                for row in groups[group].values()) for group,(n,kern,mod) in COHORTS.items()),
    }
    refs=audit['all_19_lz4_export_consumers']
    changed=audit['changed_symbol_consumers']
    zero={'versioned_imports':0,'undefined_references':0,'early_importers':0,'loaded_importers':0}
    exports=set().union(*map(set,port_contract()['exports'].values()))
    checks['lz4_review_no_direct_consumers']=(
        len(exports)==19 and set(refs)==exports and set(changed)==set(c['changed_exports'])
        and all(row==zero for row in refs.values())
        and changed=={k:refs[k] for k in changed}
        and audit['all_lz4_prefix_references']=={})
    return checks

def linked_checks(c,old,new,comparison):
    return {
        'lz4_review_exact_crc_pairs':comparison['changed_exports']==c['changed_exports'],
        'lz4_review_exact_export_count':len(old)==len(new)==c['export_count'],
        'lz4_review_exact_linked_tables':(
            canonical(old)==c['control']['linked_table_sha256']
            and canonical(new)==c['candidate']['linked_table_sha256']),
        'lz4_review_config_unchanged':not comparison['config_delta'] and not comparison['required_config_failures'],
    }

def recipe_checks(c):
    return {
        'lz4_review_exact_build_recipe':recipe_fingerprint(WORKFLOW.read_text())==c['build_recipe_sha256'],
        'lz4_review_exact_port_contract':digest(HERE/'lz4-r2-contract.json')==c['port_contract_sha256'],
    }

def object_cmd_crcs(path):
    # Reparse actual Kbuild CRC records, not just the previously emitted JSON.
    result={}
    exports=port_contract()['exports']
    for stem in STEMS:
        rows=re.findall(r'^#SYMVER\s+(\S+)\s+(0x[0-9a-fA-F]+)\s*$',(path/'lz4-kmi'/f'.{stem}.o.cmd').read_text(),re.M)
        if sorted(n for n,v in rows)!=exports[stem]:
            raise ValueError('unexpected/missing object CRC records: '+stem)
        for n,v in rows:
            if n in result or int(v,16)>0xffffffff:
                raise ValueError('duplicate/invalid object CRC')
            result[n]=f'0x{int(v,16):08x}'
    return result

def paired_checks(c,audit,a,b,old,new,comparison,la,lb,layouts,obj_a,obj_b):
    checks=consumer_checks(c,audit)
    checks.update(linked_checks(c,old,new,comparison))
    checks.update(recipe_checks(c))
    checks['lz4_review_exact_btf_delta_names']=set(layouts)==set(c['layout_delta_names'])
    for label,path,layout,obj,table in (
        ('control',a,la,obj_a,old),('candidate',b,lb,obj_b,new)):
        e=c[label]
        prefix='lz4_review_'+label
        checks[prefix+'_exact_selected_btf']=(
            canonical(layout['layouts'])==e['selected_layouts_sha256']
            and len(layout['layouts'])==e['selected_layout_count']==35
            and layout['missing_required']==e['missing_required']==[]
            and layout['missing_optional']==e['missing_optional']
            and layout['multiple_definitions']==e['multiple_definitions']
            and digest(path/'vmlinux.btf')==layout['btf_sha256']
            and all(name in layout['layouts'] and canonical(layout['layouts'][name])==value
                    for name,value in e['reviewed_layout_sha256'].items()))
        checks[prefix+'_exact_objects']=(
            obj['status']=='PASS' and obj['linked_mismatches']=={}
            and obj['object_export_counts']==e['object_export_counts']
            and len(obj['object_crc'])==19 and canonical(obj['object_crc'])==e['object_crc_sha256']
            and object_cmd_crcs(path)==obj['object_crc']
            and all(n in table and table[n][0]==crc for n,crc in obj['object_crc'].items()))
        checks[prefix+'_exact_genksyms']=all(
            canonical(type_records(path/'lz4-kmi'/f'{stem}.symtypes'))==e['symtypes_sha256'][stem]
            for stem in STEMS)
        checks[prefix+'_exact_sources_config_tools']=all(
            digest(path/name)==value for name,value in e['evidence_files_sha256'].items())
    callers=json.loads((b/'lz4-callers.json').read_text())
    checks['lz4_review_no_unreviewed_source_consumers']=(
        callers['unreviewed_internal_state_or_removed_helper_hits']==[]
        and len(callers['api_references'])==c['source_caller_count']
        and not any(set(c['changed_exports'])&set(v) for v in callers['api_references'].values()))
    host=json.loads((b/'lz4-host-tests.json').read_text())
    stack=host.pop('max_static_or_bounded_host_stack_frame')
    checks['lz4_review_full_host_tests']=(
        canonical(host)==c['host_test_semantic_sha256']
        and set(stack)=={'baseline','candidate'}
        and all(type(v) is int and 0<v<=8192 for v in stack.values()))
    return checks
