#!/usr/bin/env python3
"""Resolve moving refs once per CI run; attest the sources actually used."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

SHA = re.compile(r'[0-9a-f]{40}')
DYNAMIC = {
    'bakasu': ('https://github.com/Baka-SU/BakaSU.git', 'refs/heads/main', 'BAKA_SHA', 'kernel_workspace/common/KernelSU'),
    'susfs': ('https://gitlab.com/simonpunk/susfs4ksu.git', 'refs/heads/gki-android15-6.6', 'SUSFS_SHA', 'kernel_workspace/susfs4ksu'),
    'nomount': ('https://github.com/maxsteeel/nomount.git', 'refs/heads/dev', 'NOMOUNT_SHA', 'kernel_workspace/common/NoMount'),
    'baseband_guard': ('https://github.com/cctv18/Baseband-guard.git', 'refs/heads/master', 'BBG_SHA', 'kernel_workspace/common/Baseband-guard'),
    'autofdo': ('https://android.googlesource.com/kernel/common', 'refs/heads/android15-6.6', 'AFDO_COMMIT', None),
    'vpnhide': ('https://github.com/soranerai/vpnhide_next_backend.git', 'latest-stable-release', 'BACKEND_SHA', 'kernel_workspace/vpnhide-next-backend'),
}
AFDO_PATH = 'android/gki/aarch64/afdo/kernel.afdo'
FIXED_REPOS = {
    'mrcx_patches': ('MRCPATCH_SHA', 'kernel_workspace/kernel_patches'),
    'sukisu_patches': ('SUKIPATCH_SHA', 'kernel_workspace/SukiSU_patch'),
    'wild_patches': ('WILDPATCH_SHA', 'kernel_workspace/wildkernels_patches'),
    'build_tools': ('BUILD_TOOLS_SHA', 'kernel_workspace/build-tools'),
    'ccache_ecs': ('ECS_SHA', '/tmp/ccache-ecs'),
}
PORTS = {
    'zstd': ('916e8e70b33317d469a41ee837e47317807815c8', 'kernel_workspace/zstd-upstream', '1.6.0'),
    'lz4': ('aa4647fad575d01a874aaaadcdbe8e6a40e072f5', 'kernel_workspace/lz4-upstream', '1.11.1'),
}
INSTALLER = 'fcb882bee47bba5efd4076f8d5c2a00609c533fd'

def run(*args, timeout=90):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()

def sha256(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def dump(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def checked_sha(value):
    if not SHA.fullmatch(value):raise ValueError('invalid Git commit')
    return value

def choose_remote(text, ref):
    rows={}
    for line in text.splitlines():
        sha,name=line.split('\t',1)
        if name in rows or name not in (ref,ref+'^{}'):raise ValueError('unexpected/duplicate remote ref')
        rows[name]=checked_sha(sha)
    if ref not in rows:raise ValueError('remote ref absent')
    if not ref.startswith('refs/tags/') and len(rows)!=1:raise ValueError('unexpected peeled branch')
    return rows.get(ref+'^{}',rows[ref])

VPNHIDE_RELEASE_URL = 'https://api.github.com/repos/soranerai/vpnhide_next_backend/releases/latest'
API_ATTEMPTS = 3
API_MAX_WAIT = 120


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not forward the workflow credential to another endpoint."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def number_header(headers, name):
    value = headers.get(name, '')
    return int(value) if re.fullmatch(r'[0-9]{1,12}', value) else None


def latest_vpnhide_release():
    token = os.environ.get('GITHUB_TOKEN', '')
    headers = {'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28',
               'User-Agent': 'actions-oplus-dependency-resolver'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    opener = urllib.request.build_opener(NoRedirect())
    for attempt in range(API_ATTEMPTS):
        delay = None
        try:
            request = urllib.request.Request(VPNHIDE_RELEASE_URL, headers=headers)
            with opener.open(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            status = error.code
            remaining = number_header(error.headers, 'X-RateLimit-Remaining')
            reset = number_header(error.headers, 'X-RateLimit-Reset')
            retry_after = number_header(error.headers, 'Retry-After')
            try:
                payload = json.loads(error.read(8192))
                message = str(payload.get('message', '')).lower()
            except (ValueError, AttributeError):
                message = ''
            finally:
                error.close()
            # Log classifications and numeric headers, not arbitrary response
            # bodies or request headers (which could contain credentials).
            limited = status in (403, 429) and (
                status == 429 or remaining == 0 or retry_after is not None
                or 'rate limit' in message or 'abuse detection' in message)
            if limited:
                reason = 'rate limited'
                if remaining == 0 and reset is not None:
                    delay = max(1, reset - int(time.time()) + 1)
                if retry_after is not None:
                    delay = max(delay or 0, retry_after, 1)
                if delay is None:
                    delay = 60 * (2 ** attempt)
            elif status in (500, 502, 503, 504):
                reason = 'temporary server error'
                delay = max(2 ** attempt, retry_after or 0)
            elif 'resource not accessible by integration' in message:
                reason = 'token cannot access resource'
            elif status == 401:
                reason = 'authentication rejected'
            else:
                reason = 'non-retryable response'
            diagnostic = (f'VPNHide release API: HTTP {status} ({reason}); '
                          f'authenticated={bool(token)}, remaining={remaining}, '
                          f'reset={reset}, retry_after={retry_after}')
        except (urllib.error.URLError, TimeoutError) as error:
            diagnostic = f'VPNHide release API: network failure ({type(error).__name__})'
            delay = 2 ** attempt
        print(diagnostic, file=sys.stderr, flush=True)
        if delay is None or attempt + 1 == API_ATTEMPTS or delay > API_MAX_WAIT:
            raise RuntimeError(diagnostic + '; stopping without selecting a stale release') from None
        print(f'Retrying release API in {delay}s', file=sys.stderr, flush=True)
        time.sleep(delay)
    raise AssertionError('unreachable')


def stable_release(data):
    tag=data['tag_name']
    if data['draft'] or data['prerelease'] or not re.fullmatch(r'v?[0-9]+\.[0-9]+\.[0-9]+',tag):
        raise ValueError('latest release is not a supported stable version')
    return tag

def enabled(name, inputs):
    return {'bakasu':inputs['ksu_type']=='ReSukiSU','susfs':inputs['SUSFS'],
            'nomount':True,'baseband_guard':inputs['baseband_guard'],
            'autofdo':inputs['lto_type']=='thin','vpnhide':True}[name]

def resolve(w):
    inputs=json.loads(os.environ['BUILD_INPUTS_JSON'])
    result={}
    exports=[]
    for name,(url,ref,env,path) in DYNAMIC.items():
        if not enabled(name,inputs):
            result[name]={'enabled':False,'repository':url,'requested_ref':ref}
            continue
        extra={}
        if name=='vpnhide':
            release=latest_vpnhide_release()
            tag=stable_release(release)
            ref='refs/tags/'+tag
            extra={'release_tag':tag,'release_published_at':release['published_at']}
            exports.append(('VPNHIDE_TAG',tag))
        args=[ref]+([ref+'^{}'] if ref.startswith('refs/tags/') else [])
        commit=choose_remote(run('git','ls-remote','--exit-code',url,*args),ref)
        result[name]={'enabled':True,'repository':url,'requested_ref':ref,'commit':commit,**extra}
        exports.append((env,commit))
        print(f'{name}: {ref} -> {commit}',flush=True)
    dump(w/'production-evidence/dynamic-resolved.json',result)
    with Path(os.environ['GITHUB_ENV']).open('a') as f:
        for k,v in exports:f.write(f'{k}={v}\n')
    with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as f:
        f.write('\n### Resolved dynamic inputs\n\n')
        for k,v in result.items():
            f.write(f"- {k}: {v['requested_ref']} -> {v.get('commit','disabled')}\n")

def repo_info(path, expected=None):
    if not (path/'.git').exists():raise ValueError(f'not a Git checkout: {path}')
    def git(*args):return run('git','-C',str(path),*args)
    commit=checked_sha(git('rev-parse','HEAD'))
    if expected is not None and commit!=expected:raise ValueError(f'{path}: wrong checked-out commit')
    shallow=git('rev-parse','--is-shallow-repository')=='true'
    return {'commit':commit,'tree':checked_sha(git('rev-parse','HEAD^{tree}')),
            'committed_at':git('show','-s','--format=%cI','HEAD'),
            'describe':git('describe','--tags','--always','--dirty'),
            'shallow':shallow,'commit_count':None if shallow else int(git('rev-list','--count','HEAD'))}

def literal_version(path, macro):
    matches=re.findall(r'^\s*#\s*define\s+'+re.escape(macro)+r'\s+([^\s/]+)',path.read_text(),re.M)
    if len(matches)!=1:raise ValueError(f'{path}: expected one {macro}')
    return matches[0].strip('"')

def load_resolved(w,inputs):
    result=json.loads((w/'production-evidence/dynamic-resolved.json').read_text())
    if set(result)!=set(DYNAMIC):raise ValueError('dynamic resolution inventory mismatch')
    for name,(url,ref,env,path) in DYNAMIC.items():
        row=result[name]
        if row['enabled'] is not enabled(name,inputs) or row['repository']!=url:raise ValueError('dynamic selection mismatch')
        if not row['enabled']:continue
        if checked_sha(row['commit'])!=os.environ[env]:raise ValueError('resolved commit environment mismatch')
        if name=='vpnhide':
            if row['requested_ref']!='refs/tags/'+os.environ['VPNHIDE_TAG'] or row['release_tag']!=os.environ['VPNHIDE_TAG']:raise ValueError('VPNHide tag mismatch')
        elif row['requested_ref']!=ref:raise ValueError('dynamic branch mismatch')
    return result

def actual_dynamic(w,inputs):
    resolved=load_resolved(w,inputs)
    result={}
    for name,(_,_,_,path) in DYNAMIC.items():
        row=resolved[name].copy()
        if row['enabled']:
            if path:
                row.update(repo_info(w/path,row['commit']))
            else:
                profile=w/'kernel.afdo'
                digest=sha256(profile)
                if (w/'afdo-sha256.txt').read_text().strip()!=digest or profile.stat().st_size==0:raise ValueError('AutoFDO profile hash/size mismatch')
                row.update(path=AFDO_PATH,sha256=digest,bytes=profile.stat().st_size,
                           url=f"https://android.googlesource.com/kernel/common/+/{row['commit']}/{AFDO_PATH}?format=TEXT")
        result[name]=row
    v=result['vpnhide']
    root=w/'kernel_workspace/common'
    uapi=root/'security/vpnhide/vpnhide_uapi.h'
    upstream=w/DYNAMIC['vpnhide'][3]/'kpatch/security/vpnhide/vpnhide_uapi.h'
    code=literal_version(uapi,'VPNHIDE_VERSION_CODE')
    if not code.isdigit() or sha256(uapi)!=sha256(upstream):raise ValueError('VPNHide installed UAPI mismatch')
    if (w/'vpnhide-backend-revision.txt').read_text().strip()!=v['commit']:raise ValueError('VPNHide revision file mismatch')
    v.update(version_code=int(code),uapi_sha256=sha256(uapi),
             public_header_sha256=sha256(root/'include/linux/vpnhide.h'),
             private_header_sha256=sha256(root/'security/vpnhide/vpnhide.h'))
    n=result['nomount']
    if n['shallow']:raise ValueError('NoMount requires full Git history for driver version')
    header=w/DYNAMIC['nomount'][3]/'kernel/src/nomount.h'
    if header.is_file():
        try:
            n['driver_base_version']=literal_version(header,'NOMOUNT_BASE_VERSION')
            n['source_driver_version']=f"{n['driver_base_version']} ({n['commit_count']})"
        except ValueError:pass
    prop=w/DYNAMIC['nomount'][3]/'module/module.prop'
    if prop.is_file():
        for l in prop.read_text().splitlines():
            if l.startswith('version='):n['module_version']=l.split('=',1)[1]
    if result['bakasu']['enabled'] and result['bakasu']['shallow']:raise ValueError('BakaSU requires full history')
    if result['susfs']['enabled']:
        p=root/'include/linux/susfs.h'
        if p.is_file():
            try:result['susfs']['source_version']=literal_version(p,'SUSFS_VERSION')
            except ValueError:pass # actual Kbuild line is recorded after compilation
    return result

def actual_fixed(w,inputs):
    result={}
    for name,(env,path) in FIXED_REPOS.items():
        result[name]=repo_info(w/path,checked_sha(os.environ[env]))
    for name,(commit,path,version) in PORTS.items():
        result[name]={'enabled':inputs['lz4_enable'],'version':version}
        if inputs['lz4_enable']:result[name].update(repo_info(w/path,commit))
    result['kernel']={'commit':checked_sha(os.environ['KERNEL_SHA'])}
    if (w/'kernel-source-revision.txt').read_text().strip()!=result['kernel']['commit']:raise ValueError('base kernel revision mismatch')
    result['clang']={'revision':os.environ['CLANG_REV'],'prebuilts_commit':checked_sha(os.environ['CLANG_GIT']),
        'version':(w/'clang-version.txt').read_text().strip(),
        'binaries':{n:sha256(w/'kernel_workspace'/os.environ['CLANG_REV']/'bin'/n) for n in ('clang','ld.lld')}}
    result['ccache_ecs'].update(version=(w/'ccache-version.txt').read_text().strip(),
                               binary_sha256=sha256(Path('/usr/local/bin/ccache')))
    result['anykernel3']={'commit':INSTALLER,'status':'selected_for_packaging'}
    if inputs['ksu_type']!='ReSukiSU':
        path='KernelSU-Next' if inputs['ksu_type']=='KernelSU Next' else 'KernelSU'
        result['alternative_root']={'variant':inputs['ksu_type'],**repo_info(w/'kernel_workspace/common'/path)}
    return result

def stable_identity(row):
    # describe/dirty and shallow/count can change if Kbuild fetches tags or
    # unshallows BBG. Compare the actual commit and tree, not tag availability.
    return {k:v for k,v in row.items() if k not in ('describe','shallow','commit_count')}

def check_record(w,inputs):
    recorded=json.loads((w/'production-evidence/dependency-versions.json').read_text())
    current=actual_dynamic(w,inputs)
    if {k:stable_identity(v) for k,v in current.items()}!={k:stable_identity(v) for k,v in recorded['dynamic'].items()}:
        raise ValueError('dynamic source identity changed after preparation')
    fixed=actual_fixed(w,inputs)
    if {k:stable_identity(v) for k,v in fixed.items()}!={k:stable_identity(v) for k,v in recorded['fixed'].items()}:
        raise ValueError('fixed source/tool identity changed after preparation')
    return recorded

def record(w):
    inputs=json.loads(os.environ['BUILD_INPUTS_JSON'])
    data={'schema':1,'workflow_commit':checked_sha(os.environ['GITHUB_SHA']),
          'dynamic':actual_dynamic(w,inputs),'fixed':actual_fixed(w,inputs)}
    reference=json.loads((Path(__file__).with_name('production-refresh-contract.json')).read_text())
    data['reference_comparison']={
        'reference_run':reference['reviewed_run'],
        'afdo_reference_sha256':reference['reference_afdo_sha256'],
        'afdo_content_matches_reference':data['dynamic']['autofdo'].get('sha256')==reference['reference_afdo_sha256'] if data['dynamic']['autofdo']['enabled'] else None,
        'vpnhide_reference_commit':reference['reference_vpnhide_commit'],
        'vpnhide_commit_matches_reference':data['dynamic']['vpnhide']['commit']==reference['reference_vpnhide_commit'],
    }
    dump(w/'production-evidence/dependency-versions.json',data)
    print(json.dumps(data,indent=2,sort_keys=True))
    write_log(w,data)

def write_log(w,data):
    lines=['=== Dependency versions ===','Workflow commit: '+data['workflow_commit']]
    for group in ('dynamic','fixed'):
        for name,row in data[group].items():
            lines.append(f'{name} [{group}]: '+json.dumps(row,sort_keys=True,ensure_ascii=False))
    if 'reference_comparison' in data:lines.append('Reference comparison: '+json.dumps(data['reference_comparison'],sort_keys=True))
    if 'kbuild_version_lines' in data:
        lines.extend(['=== Actual Kbuild versions ===',*data['kbuild_version_lines']])
    if 'installer' in data:lines.append('AnyKernel3 actual: '+json.dumps(data['installer'],sort_keys=True))
    if 'source_diagnostics' in data:lines.append('Source diagnostics: '+json.dumps(data['source_diagnostics'],sort_keys=True))
    (w/'production-evidence/dependencies.log').write_text('\n'.join(lines)+'\n')

def native_versions(log):
    return sorted(set(l.strip() for l in log.splitlines() if re.search(
        r'^\s*--\s+(?:BakaSU|KernelSU(?:-Next)?|ReSukiSU|SukiSU(?: Ultra)?|SUSFS(?:_VERSION)?|BBG|Baseband.guard|NoMount).*?(?:version|commit|SUSFS_VERSION|repo)',l,re.I)
        or re.search(r'^\s*--\s+SUSFS_VERSION:',l)))

def bakasu_driver_version(lines):
    versions={m[1] for l in lines if (m:=re.fullmatch(r'-- BakaSU version code: ([0-9]+)',l))}
    if len(versions)!=1:raise ValueError('cannot identify unique actual BakaSU driver version from Kbuild')
    return versions.pop()

def finalize(w, log):
    inputs=json.loads(os.environ['BUILD_INPUTS_JSON'])
    data=check_record(w,inputs)
    data['kbuild_version_lines']=native_versions(log.read_text(errors='replace'))
    if inputs['ksu_type']=='ReSukiSU':
        value=bakasu_driver_version(data['kbuild_version_lines'])
        data['dynamic']['bakasu']['actual_driver_version_code']=int(value)
        # use the actual compiled version in the existing package name
        with Path(os.environ['GITHUB_ENV']).open('a') as f:f.write('KSUVER='+value+'\n')
    p=w/'production-evidence/source-diagnostics.json'
    if p.is_file():data['source_diagnostics']=json.loads(p.read_text())
    dump(w/'production-evidence/dependency-versions-final.json',data)
    write_log(w,data)
    print((w/'production-evidence/dependencies.log').read_text())
    with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as f:
        f.write('\n### Actual dependency versions\n\n```text\n'+(w/'production-evidence/dependencies.log').read_text()+'```\n')

def installer(w,path):
    data=json.loads((w/'production-evidence/dependency-versions-final.json').read_text())
    data['installer']=repo_info(path,INSTALLER)
    dump(w/'production-evidence/dependency-versions-final.json',data)
    write_log(w,data)
    print('AnyKernel3 actual:',json.dumps(data['installer'],sort_keys=True))

if __name__=='__main__':
    action,*args=sys.argv[1:]
    if action=='resolve':resolve(Path(args[0]))
    elif action=='record':record(Path(args[0]))
    elif action=='finalize':finalize(*map(Path,args))
    elif action=='installer':installer(*map(Path,args))
    else:raise SystemExit('unknown action')
