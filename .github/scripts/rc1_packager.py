#!/usr/bin/env python3
"""RC1 only: package the same ARM64 Image that passed the exact combined gate.

No deployment, device interaction, release publishing or optional module payload.
The previous installer payload is pinned by commit, tree, content and modes.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile

from combined_admission import paired, RC_BRANCH, CONTRACT as COMBINED_CONTRACT
from dependency_kmi_gate import unique_evidence
from pinned_lz4_control import read_pin, verify_evidence, reference_record

HERE=Path(__file__).resolve().parent
CONTRACT=HERE/'rc1-packaging-contract.json'
IMAGE_MEMBER='Image'

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def dump(path,value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')

def read_contract():
    c=json.loads(CONTRACT.read_text())
    if (c['schema'],c['branch'],c['profile'],c['package_kind'])!=(1,RC_BRANCH,'combined-r2','UNTESTED_RC1'):
        raise ValueError('unexpected RC contract')
    if c['commit']!='fcb882bee47bba5efd4076f8d5c2a00609c533fd' or c['tree']!='604a903df9c86fdb7eb05672395995f980897b73':
        raise ValueError('unexpected installer commit/tree')
    if c['optional_modules']!=[] or len(c['files'])!=12 or len(c['expected_checks'])!=37:
        raise ValueError('unexpected package scope')
    if c['tested_contract_sha256']!=sha(COMBINED_CONTRACT):
        raise ValueError('combined contract drift')
    for name in c['files']:
        p=PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or name==IMAGE_MEMBER or name.endswith(('.zip','.ko')) or p.parts[0].startswith('.'):
            raise ValueError('unexpected installer member')
    return c

def ci_identity():
    if os.environ.get('GITHUB_REPOSITORY')!='rolling-beans/actions_oplus_sm8750' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch':
        raise ValueError('RC must be a manual dispatch in the authorized repository')
    if os.environ.get('GITHUB_REF')!='refs/heads/'+RC_BRANCH or os.environ.get('GITHUB_REF_NAME')!=RC_BRANCH:
        raise ValueError('RC packaging is restricted to its dedicated branch')
    head=os.environ['GITHUB_SHA'];run=os.environ['GITHUB_RUN_ID'];attempt=os.environ['GITHUB_RUN_ATTEMPT']
    if not re.fullmatch(r'[0-9a-f]{40}',head) or not re.fullmatch(r'[1-9][0-9]*',run) or not re.fullmatch(r'[1-9][0-9]*',attempt):
        raise ValueError('invalid CI identity')
    return {'head_sha':head,'run_id':run,'run_attempt':attempt,'branch':RC_BRANCH}

def checked_report(c,report):
    if (report['status']!='PASS' or report['profile']!='combined-r2'
        or report['admission']!='EXACT_COMBINED_DELTA'
        or set(report['checks'])!=set(c['expected_checks'])
        or not all(v is True for v in report['checks'].values())
        or report['control_reference']!=reference_record()
        or report['boot_tested'] is not False or report['flash_authorized'] is not False):
        raise ValueError('full combined KMI gate is not satisfied')
    if len(report['comparison']['changed_exports'])!=16 or len(report['layout_delta'])!=4 or len(report['source_delta'])!=37:
        raise ValueError('unexpected admitted delta')
    return report

def image_info(image,evidence):
    if not image.is_file() or image.is_symlink():raise ValueError('not an ordinary Image')
    fields=(evidence/'image.sha256').read_text().split()
    if len(fields)!=2 or not re.fullmatch(r'[0-9a-f]{64}',fields[0]) or fields[1]!='kout/arch/arm64/boot/Image':
        raise ValueError('invalid Image evidence')
    h=sha(image)
    if h!=fields[0]:raise ValueError('Image differs from linked evidence')
    size=image.stat().st_size
    with image.open('rb') as f:header=f.read(64)
    if len(header)!=64 or header[56:60]!=b'ARM\x64' or size<1024*1024:
        raise ValueError('not an ARM64 Linux Image')
    image_size=struct.unpack_from('<Q',header,16)[0]
    if image_size<size or image_size>512*1024*1024:
        raise ValueError('unexpected ARM64 Image memory size')
    return {'sha256':h,'bytes':size,'header_image_size':image_size}

def gate(c,root,identity,report_path):
    if paired(root,report_path,identity['head_sha'],identity['branch'])!=0:
        raise ValueError('combined KMI gate failed')
    return checked_report(c,json.loads(report_path.read_text()))

def approval(c,identity,report,image,evidence):
    return {'schema':1,'kind':'RC1_IMAGE_TRANSFER_NOT_BOOT_AUTHORIZATION',
        'ci':identity,'installer_commit':c['commit'],
        'combined_contract_sha256':c['tested_contract_sha256'],
        'image':image_info(image,evidence),'report':checked_report(c,report),
        'boot_tested':False,'flash_authorized':False}

def approve(root,image,destination):
    c=read_contract();identity=ci_identity()
    if destination.exists():raise ValueError('transfer destination already exists')
    with tempfile.TemporaryDirectory(prefix='rc1-gate-',dir=destination.parent) as tmp:
        report=gate(c,root,identity,Path(tmp)/'paired.json')
    candidate=unique_evidence(root,'combined-r2')
    data=approval(c,identity,report,image,candidate)
    destination.mkdir()
    shutil.copyfile(image,destination/'Image')
    if sha(destination/'Image')!=data['image']['sha256']:
        raise ValueError('Image transfer copy mismatch')
    dump(destination/'admission.json',data)
    print('RC1_IMAGE_GATE_PASS',data['image']['sha256'])

def verify_installer(c,root):
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    if git('rev-parse','HEAD')!=c['commit'] or git('rev-parse','HEAD^{tree}')!=c['tree']:
        raise ValueError('installer revision mismatch')
    actual={}
    for line in git('ls-tree','-r','HEAD').splitlines():
        info,name=line.split('\t',1);mode,kind,blob=info.split()
        if name.startswith('.'):continue
        if kind!='blob' or mode not in ('100644','100755'):
            raise ValueError('unsupported installer entry: '+name)
        actual[name]=(mode,blob)
    if actual!={k:(v['mode'],v['git_blob']) for k,v in c['files'].items()}:
        raise ValueError('installer tree inventory mismatch')
    verify_payload(c,root)

def verify_payload(c,root):
    actual=set()
    for p in root.rglob('*'):
        rel=p.relative_to(root)
        if rel.parts[0].startswith('.'):continue
        if p.is_symlink():raise ValueError('installer symlink')
        if p.is_file():actual.add(rel.as_posix())
    if actual!=set(c['files']):raise ValueError('unexpected installer payload files')
    for name,v in c['files'].items():
        p=root/name
        if sha(p)!=v['sha256'] or p.stat().st_size!=v['size'] or stat.S_IMODE(p.stat().st_mode)!=int(v['mode'],8)&0o777:
            raise ValueError('installer payload mismatch: '+name)

def write_zip(c,root,image,path,comment):
    # Explicit file allowlist, preserving exact Unix mode bits of the old
    # package. No glob of the source tree, no nested module ZIP.
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,src,mode in [(IMAGE_MEMBER,image,'100644')]+[(n,root/n,c['files'][n]['mode']) for n in sorted(c['files'])]:
            i=zipfile.ZipInfo(name,date_time=(2026,12,4,0,0,0))
            i.create_system=3;i.external_attr=int(mode,8)<<16
            i.compress_type=zipfile.ZIP_DEFLATED
            with src.open('rb') as f,z.open(i,'w') as o:shutil.copyfileobj(f,o,1024*1024)
        z.comment=comment.encode()

def verify_zip(c,path,image_hash,comment):
    expected={IMAGE_MEMBER:{'sha256':image_hash,'mode':'100644'},**c['files']}
    with zipfile.ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)!=len(expected) or {i.filename for i in entries}!=set(expected) or z.comment!=comment.encode():
            raise ValueError('unexpected RC archive members/comment')
        for i in entries:
            v=expected[i.filename]
            if i.create_system!=3 or i.external_attr>>16!=int(v['mode'],8):
                raise ValueError('RC archive mode mismatch: '+i.filename)
            h=hashlib.sha256()
            with z.open(i) as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
            if h.hexdigest()!=v['sha256'] or ('size' in v and i.file_size!=v['size']):
                raise ValueError('RC archive member mismatch: '+i.filename)

def package(root,transfer,installer,destination):
    c=read_contract();identity=ci_identity()
    if destination.exists():raise ValueError('package destination already exists')
    if {p.name for p in transfer.iterdir()}!={'Image','admission.json'} or any(p.is_symlink() or not p.is_file() for p in transfer.iterdir()):
        raise ValueError('unexpected Image transfer contents')
    candidate=unique_evidence(root,'combined-r2')
    with tempfile.TemporaryDirectory(prefix='rc1-package-',dir=destination.parent) as tmp:
        report=gate(c,root,identity,Path(tmp)/'paired.json')
        info=approval(c,identity,report,transfer/'Image',candidate)
        if json.loads((transfer/'admission.json').read_text())!=info:
            raise ValueError('transferred approval differs from independently checked result')
        verify_installer(c,installer)
        name='AnyKernel3_OnePlus13_ReSukiSU_6.6.144_combined-r2-RC1_'+identity['head_sha'][:8]+'.zip'
        comment=('UNTESTED RC1 - OnePlus 13 PJZ110 only; do not treat as boot validated.\n'
                 'Run: '+identity['run_id']+' attempt '+identity['run_attempt']+'\nCommit: '+identity['head_sha']+
                 '\nInstaller: '+c['commit']+'\nImage SHA256: '+info['image']['sha256']+'\nKMI: EXACT_COMBINED_DELTA PASS (37/37)\n')
        p=Path(tmp)/name
        write_zip(c,installer,transfer/'Image',p,comment)
        verify_zip(c,p,info['image']['sha256'],comment)
        result={'schema':1,'status':'RC1_PACKAGING_PASS_NOT_BOOT_TESTED','ci':identity,'image':info['image'],
            'installer_commit':c['commit'],'installer_tree':c['tree'],'package_name':name,
            'package_sha256':sha(p),'package_bytes':p.stat().st_size,'installer_files':len(c['files']),
            'optional_modules':[],'kmi_checks':report['checks'],'control_reference':report['control_reference'],
            'boot_tested':False,'flash_authorized':False}
        destination.mkdir()
        shutil.copyfile(p,destination/name)
        if sha(destination/name)!=result['package_sha256']:raise ValueError('package copy mismatch')
        dump(destination/'rc1-manifest.json',result)
        (destination/'SHA256SUMS').write_text(result['package_sha256']+'  '+name+'\n')
        print('RC1_PACKAGING_PASS',name,result['package_sha256'])

if __name__=='__main__':
    action,*args=sys.argv[1:]
    if action=='approve':approve(*map(Path,args))
    elif action=='package':package(*map(Path,args))
    else:raise SystemExit('usage: rc1_packager.py approve PAIR IMAGE TRANSFER | package PAIR TRANSFER INSTALLER OUTPUT')
