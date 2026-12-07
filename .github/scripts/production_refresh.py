#!/usr/bin/env python3
"""Production integrity gate: dynamic source revisions, fixed ABI contract.

Source hashes are diagnostic, not a fixed admission list. For the default
input combination the resolved config, linked CRCs/BTF and reviewed library
object/type contracts remain exact. Other input combinations remain
integrity-only. Source identities must match the per-run resolution.
The explicit PowerDiag experiment retains the same linked ABI contract and
permits exactly one additional bool, backed by an independently verified patch.
"""
import gzip
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import sys

from dependency_kmi_gate import config, symvers, digest
from dependency_btf_layout import snapshot
from lz4_r2 import LZ4_REQUIRED
from zstd_r2 import parse_source_manifest
from dependency_versions import check_record

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / 'production-refresh-contract.json'
IMAGE = 'kout/arch/arm64/boot/Image'
REVIEWED = 'DEFAULT_INPUTS_RC2_ABI_CONTRACT'
OTHER = 'OTHER_INPUTS_INTEGRITY_ONLY'
POWERDIAG = 'op13-pstore-v1'
POWERDIAG_REVIEWED = 'POWERDIAG_R1_RC2_ABI_CONTRACT'
POWERDIAG_SYMBOL = 'CONFIG_PSTORE_RAM_POWERDIAG'

def canonical(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')

def read_contract():
    c = json.loads(CONTRACT.read_text())
    if (c['schema'], c['reviewed_run'], c['export_count'], c['expected_source_count'], c['layout_count']) != (1, 47328871879, 17453, 45412, 35):
        raise ValueError('unexpected production contract identity')
    if c['source_transition'] != {
        'kernel/Makefile': [
            '47e652fab4624987d1080145009b26384c2b8c276ebc5e5c7574dde7870c7602',
            '7b70fc48af78360baf7c2247c5d6286ea34e2bc56c025ab850d624e9eee47c28'],
        'kernel/Makefile.orig': [
            '7b70fc48af78360baf7c2247c5d6286ea34e2bc56c025ab850d624e9eee47c28', None],
    }:
        raise ValueError('unexpected IKCONFIG source transition')
    if set(c['non_kernel_inputs']) != {'github_release', 'ksumi_lkm'} or len(c['default_inputs']) != 25:
        raise ValueError('unexpected input contract')
    if sum(len(x['object_crc']) for x in c['objects'].values()) != 67:
        raise ValueError('unexpected object contract')
    return c

def select_inputs(c, inputs, powerdiag_profile='disabled'):
    defaults = c['default_inputs']
    if not isinstance(inputs, dict) or set(inputs) != set(defaults):
        raise ValueError('workflow input set changed; review its contract')
    if any(type(inputs[k]) is not type(v) for k, v in defaults.items()):
        raise ValueError('workflow input types changed')
    differences = {k: [defaults[k], inputs[k]] for k in sorted(defaults)
                   if k not in c['non_kernel_inputs'] and inputs[k] != defaults[k]}
    if powerdiag_profile not in ('disabled', POWERDIAG):
        raise ValueError('unknown power diagnostic profile')
    if powerdiag_profile == POWERDIAG and differences:
        raise ValueError('power diagnostics require the reviewed default kernel inputs')
    profile = POWERDIAG_REVIEWED if powerdiag_profile == POWERDIAG else (OTHER if differences else REVIEWED)
    return {'profile': profile, 'powerdiag_profile': powerdiag_profile,
            'reviewed_default': not differences, 'kernel_input_differences': differences,
            'inputs': inputs}

def select(evidence):
    result = select_inputs(read_contract(), json.loads(os.environ['BUILD_INPUTS_JSON']),
                           os.environ.get('POWERDIAG_PROFILE', 'disabled'))
    dump(evidence / 'selection.json', result)
    with Path(os.environ['GITHUB_ENV']).open('a') as f:
        f.write('REVIEWED_DEFAULT=' + str(result['reviewed_default']).lower() + '\n')
    print(result['profile'])
    if not result['reviewed_default']:
        print('::warning title=Non-reviewed build options::Exact RC2 KMI admission applies only to the reviewed defaults.')

def check_selection(c, w):
    result = select_inputs(c, json.loads(os.environ['BUILD_INPUTS_JSON']),
                           os.environ.get('POWERDIAG_PROFILE', 'disabled'))
    if result != json.loads((w/'production-evidence/selection.json').read_text()):
        raise ValueError('build selection changed')
    if os.environ.get('REVIEWED_DEFAULT') != str(result['reviewed_default']).lower():
        raise ValueError('profile environment mismatch')
    return result

def config_checks(c, path, selection):
    actual = config(path)
    checks = {
        'config_modversions': actual.get('CONFIG_MODVERSIONS') == 'y',
        'config_vpnhide': actual.get('CONFIG_VPNHIDE') == 'y',
        'config_no_stream_parser': actual.get('CONFIG_BPF_STREAM_PARSER') == 'n' and actual.get('CONFIG_STREAM_PARSER') not in ('m','y'),
        'config_ikconfig': actual.get('CONFIG_IKCONFIG') == actual.get('CONFIG_IKCONFIG_PROC') == 'y',
        'config_requested_ipv6_nat': not selection['inputs']['ip_set_enable'] or actual.get('CONFIG_IP6_NF_NAT') == 'y',
    }
    if selection['reviewed_default']:
        if selection['powerdiag_profile'] == POWERDIAG:
            # One added bool is the entire allowed delta. Retain the byte-level
            # contract as well as semantic equality for every existing option.
            line = (POWERDIAG_SYMBOL + '=y\n').encode()
            raw = path.read_bytes()
            checks['powerdiag_config_enabled_once'] = actual.get(POWERDIAG_SYMBOL) == 'y' and raw.splitlines(keepends=True).count(line) == 1
            baseline = dict(actual)
            baseline.pop(POWERDIAG_SYMBOL, None)
            projected = b''.join(row for row in raw.splitlines(keepends=True) if row != line)
            checks['exact_rc2_build_config_plus_powerdiag'] = (
                hashlib.sha256(projected).hexdigest() == c['config_raw_sha256']
                and canonical(baseline) == c['config_canonical_sha256'])
        else:
            checks['exact_rc2_build_config'] = digest(path) == c['config_raw_sha256'] and canonical(actual) == c['config_canonical_sha256']
    return checks

def source_checks(c, e, makefile):
    rows = parse_source_manifest(e/'source-files.sha256')
    return {
        'prepared_source_manifest_recorded': bool(rows) and rows.get('kernel/Makefile') == digest(makefile),
        'ipv6_nat_reporting_patch_not_present': b'define config_fix' not in makefile.read_bytes(),
    }

def source_diagnostics(c,e):
    rows=parse_source_manifest(e/'source-files.sha256')
    return {'actual_count':len(rows),'reference_count':c['expected_source_count'],
        'actual_sha256':canonical(rows),'reference_sha256':c['expected_source_sha256'],
        'matches_reference':len(rows)==c['expected_source_count'] and canonical(rows)==c['expected_source_sha256'],
        'actual_revisions_sha256':digest(e/'source-revisions.txt'),
        'reference_revisions_sha256':c['source_revisions_sha256'],
        'actual_top_level_sha256':digest(e/'source-top-level.sha256'),
        'reference_top_level_sha256':c['source_top_level_sha256'],
        'policy':'diagnostic_only_not_a_fixed_source_gate'}

def evidence_identity(w, selection):
    e=w/'experiment-evidence'
    result = {k:digest(e/k) for k in ('source-files.sha256','source-revisions.txt','source-top-level.sha256')} | {
        'dynamic_resolved':digest(w/'production-evidence/dynamic-resolved.json'),
        'dependency_versions':digest(w/'production-evidence/dependency-versions.json')}
    if selection['powerdiag_profile'] == POWERDIAG:
        result['powerdiag_source'] = digest(w/'production-evidence/powerdiag-source-verified.json')
    return result

def powerdiag_checks(w, selection):
    if selection['powerdiag_profile'] != POWERDIAG:
        return {}
    # Reconstruct and verify the exact guarded patch, including pinned original
    # source identities, at both preflight and final admission. The report alone
    # is not trusted as evidence that the actual source still matches.
    from powerdiag_kernel import verify_source
    actual = verify_source(w/'kernel_workspace/common')
    recorded = json.loads((w/'production-evidence/powerdiag-source-verified.json').read_text())
    return {'powerdiag_exact_source_adapter': actual['status'] == 'VERIFIED'
            and actual['profile'] == POWERDIAG and actual == recorded}

def port_checks(c, e, reviewed):
    checks = {}
    for lib, h in c['port_contract_sha256'].items():
        checks[lib+'_port_contract'] = digest(HERE/f'{lib}-r2-contract.json') == h
    l = json.loads((e/'lz4-host-tests.json').read_text())
    stack = l.pop('max_static_or_bounded_host_stack_frame')
    checks['lz4_host_semantics'] = (canonical(l) == c['lz4_host_semantic_sha256']
        and set(stack) == {'baseline','candidate'} and all(type(v) is int and 0<v<=8192 for v in stack.values()))
    checks['lz4_exact_sources_and_host_gate'] = all(digest(e/k) == h for k,h in c['port_file_sha256'].items()
        if k.startswith('lz4-') and k != 'lz4-callers.json')
    checks['zstd_exact_sources_and_host_gate'] = all(digest(e/k) == h for k,h in c['port_file_sha256'].items() if k.startswith('zstd-'))
    checks['lz4_no_new_private_references'] = json.loads((e/'lz4-callers.json').read_text())['unreviewed_internal_state_or_removed_helper_hits'] == []
    return checks

def tool_checks(c, w, selection, ecs=Path('/usr/local/bin/ccache')):
    clang = w/'kernel_workspace/clang-r614150/bin'
    fields = (w/'ccache-binary.sha256').read_text().split()
    version = (w/'ccache-version.txt').read_text().splitlines(keepends=True)
    head = os.environ['GITHUB_SHA']
    branch = os.environ['GITHUB_REF_NAME']
    if not re.fullmatch(r'[0-9a-f]{40}',head):
        raise ValueError('invalid workflow commit')
    checks = {
        'exact_clang_binaries': all(digest(clang/n)==h for n,h in c['clang_files'].items()),
        'exact_clang_version': digest(w/'clang-version.txt')==c['clang_version_sha256'],
        'exact_ecs_source': (w/'ccache-source-revision.txt').read_text().strip()==c['ecs_sha'],
        'exact_compiler_invocation': (w/'compiler-invocation.txt').read_text().strip()=='/usr/local/bin/ccache clang',
        'ecs_binary_attested': len(fields)==2 and fields[1]=='/usr/local/bin/ccache' and digest(ecs)==fields[0],
        'ecs_version_and_features': bool(version) and version[0]==f'ccache version {branch}.{head[:8]}\n' and hashlib.sha256(''.join(version[1:]).encode()).hexdigest()==c['ecs_version_tail_sha256'],
        'exact_build_tools_revision': (w/'build-tools-revision.txt').read_text().strip()==c['build_tools_sha'],
        'resolved_backend_revision': (w/'vpnhide-backend-revision.txt').read_text().strip()==os.environ['BACKEND_SHA'],
    }
    if selection['inputs']['lto_type']=='thin':
        checks['resolved_afdo_profile']=(w/'afdo-sha256.txt').read_text().strip()==digest(w/'kernel.afdo') and (w/'kernel.afdo').stat().st_size>0
    return checks

def preflight_checks(c,w,selection):
    e=w/'experiment-evidence'
    checks=config_checks(c,w/'kout/.config',selection)
    checks.update(tool_checks(c,w,selection))
    if selection['inputs']['lz4_enable']:
        checks.update(port_checks(c,e,selection['reviewed_default']))
    checks.update(source_checks(c,e,w/'kernel_workspace/common/kernel/Makefile'))
    checks.update(powerdiag_checks(w,selection))
    check_record(w,selection['inputs'])
    checks['actual_dependencies_match_resolved']=True
    return checks

def finish(path, result):
    dump(path,result)
    failed=[k for k,v in result['checks'].items() if v is not True]
    print(result['status'],len(result['checks']),'failed',failed)
    if failed:
        raise ValueError('production gate failed: '+', '.join(failed))

def preflight(w):
    c=read_contract();selection=check_selection(c,w)
    checks=preflight_checks(c,w,selection)
    diagnostics=source_diagnostics(c,w/'experiment-evidence')
    dump(w/'production-evidence/source-diagnostics.json',diagnostics)
    print('Source manifest diagnostic:',json.dumps(diagnostics,sort_keys=True))
    finish(w/'production-evidence/preflight.json',{
        'status':'PREFLIGHT_PASS' if all(checks.values()) else 'FAIL',
        'profile':selection['profile'],'checks':checks,'evidence_identity':evidence_identity(w,selection)})

def embedded_config(image):
    if not image.is_file() or image.is_symlink() or image.stat().st_size<1024*1024:
        raise ValueError('invalid ARM64 Image file')
    with image.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        if data[56:60]!=b'ARM\x64':
            raise ValueError('not an ARM64 Image')
        start=data.find(b'IKCFG_ST\x1f\x8b')
        if start<0:
            raise ValueError('IKCONFIG not found')
        end=data.find(b'IKCFG_ED',start+8)
        if end<0 or end-start>1024*1024 or data.find(b'IKCFG_ST\x1f\x8b',end+8)>=0:
            raise ValueError('unexpected IKCONFIG boundaries')
        raw=gzip.decompress(data[start+8:end])
        if not raw or len(raw)>1024*1024:
            raise ValueError('unexpected IKCONFIG size')
        return raw

def type_records(path):
    rows={}
    for line in path.read_text().splitlines():
        if not line.strip():continue
        key,value=line.split(' ',1)
        if key in rows or not value.strip():raise ValueError('duplicate/empty genksyms type record')
        rows[key]=value.rstrip()
    if not rows:raise ValueError('empty genksyms table')
    return rows

def object_checks(c,e,table):
    checks={}
    for lib,expected in c['objects'].items():
        p=e/f'{lib}-kmi'
        linked=json.loads((p/'linked-report.json').read_text())
        observed={};counts={}
        for stem,h in expected['symtypes_sha256'].items():
            rows=re.findall(r'^#SYMVER\s+(\S+)\s+(0x[0-9a-fA-F]+)\s*$',(p/f'.{stem}.o.cmd').read_text(),re.M)
            counts[stem]=len(rows)
            for name,v in rows:
                if name in observed or int(v,16)>0xffffffff:raise ValueError('duplicate/invalid object CRC')
                observed[name]=f'0x{int(v,16):08x}'
            checks[lib+'_exact_genksyms_'+stem]=canonical(type_records(p/f'{stem}.symtypes'))==h
        checks[lib+'_exact_object_and_linked_CRCs']=(
            linked['status']=='PASS' and not linked['linked_mismatches']
            and observed==linked['object_crc']==expected['object_crc']
            and counts==linked['object_export_counts']==expected['object_export_counts']
            and all(table.get(n,[None])[0]==v for n,v in observed.items()))
    return checks

def exact_linked_checks(c,e,table_path):
    table=symvers(table_path)
    btf=snapshot((e/'vmlinux.btf').read_bytes(),LZ4_REQUIRED)
    checks={
        'exact_rc2_linked_exports':len(table)==c['export_count'] and digest(table_path)==c['symvers_raw_sha256'] and canonical(table)==c['symvers_canonical_sha256'],
        'actual_btf_matches_record':btf==json.loads((e/'btf-layouts.json').read_text()),
        'exact_rc2_selected_btf':len(btf['layouts'])==c['layout_count'] and canonical(btf['layouts'])==c['layout_sha256'] and btf['missing_required']==[] and btf['missing_optional']==c['missing_optional'] and btf['multiple_definitions']==c['multiple_definitions'],
    }
    checks.update(object_checks(c,e,table))
    return checks

def linked(w):
    c=read_contract();selection=check_selection(c,w)
    e=w/'experiment-evidence';out=w/'production-evidence'
    checks=preflight_checks(c,w,selection)
    checks['preflight_reproduced']=(json.loads((out/'preflight.json').read_text())=={'status':'PREFLIGHT_PASS','profile':selection['profile'],'checks':checks.copy(),'evidence_identity':evidence_identity(w,selection)})
    cfg=w/'kout/.config'
    raw=embedded_config(w/IMAGE)
    (out/'embedded.config').write_bytes(raw)
    checks['embedded_config_byte_identical_to_build_config']=raw==cfg.read_bytes()
    checks['exact_build_tools_files']=digest(w/'build-tools-files.sha256')==c['build_tools_manifest_sha256']
    checks['recorded_clang_binary_hashes']=parse_source_manifest(w/'clang-binaries.sha256')==c['clang_files']
    table=w/'kout/vmlinux.symvers'
    checks['valid_linked_export_table']=bool(symvers(table))
    if selection['reviewed_default']:
        checks.update(exact_linked_checks(c,e,table))
    image_hash=digest(w/IMAGE)
    status = ('PASS_POWERDIAG_R1_ABI_MATCH' if selection['powerdiag_profile'] == POWERDIAG
              else 'PASS_DEFAULT_ABI_MATCH' if selection['reviewed_default']
              else 'PASS_INTEGRITY_ONLY_UNREVIEWED_OPTIONS')
    result={'status':status if all(checks.values()) else 'FAIL',
        'profile':selection['profile'],'reference_run':c['reviewed_run'],'checks':checks,
        'powerdiag_profile':selection['powerdiag_profile'],
        'image_sha256':image_hash,'actual_exports':len(symvers(table)),
        'embedded_config_sha256':hashlib.sha256(raw).hexdigest(),
        'ipv6_nat':config(cfg).get('CONFIG_IP6_NF_NAT'),
        'boot_tested':False,'snapshot_compatibility_reviewed':selection['reviewed_default'] and all(checks.values()),
        'source_diagnostics':source_diagnostics(c,e),'dynamic_source_runtime_reviewed':False}
    finish(out/'linked-report.json',result)
    (out/'image.sha256').write_text(image_hash+'  '+IMAGE+'\n')
    with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as f:
        f.write('\n### Kernel integrity and ABI gate\n\n- '+result['status']+' ('+str(len(checks))+' checks)\n- Embedded IKCONFIG equals build configuration\n- IPv6 NAT: '+str(result['ipv6_nat'])+'\n- Power diagnostics: '+selection['powerdiag_profile']+'\n- New Image has not been boot-tested.\n')

if __name__=='__main__':
    action,*args=sys.argv[1:]
    if action=='select':select(Path(args[0]))
    elif action=='preflight':preflight(Path(args[0]))
    elif action=='linked':linked(Path(args[0]))
    else:raise SystemExit('usage: production_refresh.py select EVIDENCE | preflight WORKSPACE | linked WORKSPACE')
