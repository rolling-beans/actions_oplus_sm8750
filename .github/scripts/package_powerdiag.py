#!/usr/bin/env python3
"""Create a deterministic, self-contained PowerDiag module ZIP and manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import zipfile

EPOCH = (1980, 1, 1, 0, 0, 0)
REQUIRED = {'module.prop', 'customize.sh', 'post-fs-data.sh', 'service.sh',
            'native/powerdiag-recorder.c'}
SOURCE_FILES = REQUIRED | {
    'skip_mount', 'lib.sh', 'collect.sh', 'private-debugfs.sh', 'late-load.sh',
    'boot-completed.sh', 'action.sh', 'uninstall.sh', 'README.md', 'LICENSE',
}
LIMIT = 8 * 1024 * 1024


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def validate_recorder(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('recorder must be a regular file')
    data = path.read_bytes()
    if len(data) < 64 or len(data) > 1024*1024 or data[:7] != b'\x7fELF\x02\x01\x01':
        raise ValueError('recorder must be a bounded little-endian ELF64')
    # ET_DYN + EM_AARCH64, with the real Android 64-bit interpreter. Do not
    # accidentally ship a host fixture or non-Android Linux executable.
    if struct.unpack_from('<HH', data, 16) != (3, 183):
        raise ValueError('recorder must be an AArch64 PIE executable')
    phoff = struct.unpack_from('<Q', data, 32)[0]
    phentsize, phnum = struct.unpack_from('<HH', data, 54)
    if phentsize != 56 or not 1 <= phnum <= 128 or phoff + phentsize*phnum > len(data):
        raise ValueError('invalid program headers')
    interpreters = []
    for i in range(phnum):
        offset = phoff+i*phentsize
        kind, _, file_offset, _, _, file_size, _, _ = struct.unpack_from('<IIQQQQQQ', data, offset)
        if file_offset+file_size > len(data):
            raise ValueError('program header exceeds recorder size')
        if kind == 3:
            interpreters.append(data[file_offset:file_offset+file_size])
    if interpreters != [b'/system/bin/linker64\x00']:
        raise ValueError('recorder requires the Android 64-bit linker')
    return data


def collect(module):
    if module.is_symlink() or not module.is_dir():
        raise ValueError('module must be a regular directory')
    result = {}
    for path in sorted(module.rglob('*')):
        name = path.relative_to(module).as_posix()
        if path.is_symlink():
            raise ValueError('symlink in module: '+name)
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError('special file in module: '+name)
        if (any(part.startswith('.') or part == '__pycache__' for part in path.relative_to(module).parts)
                or path.suffix in ('.pyc', '.o', '.zip') or name.startswith('bin/')):
            raise ValueError('unexpected generated/private module file: '+name)
        if name not in SOURCE_FILES:
            raise ValueError('unreviewed module source path: '+name)
        data = path.read_bytes()
        if len(data) > LIMIT:
            raise ValueError('module input too large: '+name)
        if b'\x00' in data:
            raise ValueError('binary data in module source: '+name)
        mode = 0o755 if name.endswith('.sh') or name.endswith('/update-binary') else 0o644
        result[name] = (data, mode)
    if not REQUIRED <= set(result):
        raise ValueError('missing module files: '+', '.join(sorted(REQUIRED-set(result))))
    return result


def package(module, output, recorder, revision, build_report=None):
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('a full source commit SHA is required')
    files = collect(module)
    binary = validate_recorder(recorder)
    files['bin/powerdiag-recorder'] = (binary, 0o755)
    if build_report is not None:
        report_bytes = build_report.read_bytes()
        report = json.loads(report_bytes)
        if (report['binary_sha256'] != sha256(binary)
                or report['source_sha256'] != sha256(files['native/powerdiag-recorder.c'][0])
                or report['ndk_revision'] != '27.2.12479018'
                or report['target'] != 'aarch64-linux-android26'):
            raise ValueError('recorder build report does not match packaged binary/source')
        files['recorder-build.json'] = (report_bytes, 0o644)
    if sum(len(data) for data, _ in files.values()) > LIMIT:
        raise ValueError('module total input size exceeds limit')
    manifest = {'schema': 1, 'source_commit': revision, 'boot_tested': False,
                'files': {name: {'sha256': sha256(data), 'bytes': len(data), 'mode': oct(mode)}
                          for name, (data, mode) in sorted(files.items())}}
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True)+'\n').encode()
    files['build-manifest.json'] = (manifest_bytes, 0o644)
    output.mkdir(parents=True, exist_ok=True)
    archive = output/('powerdiag-r1-'+revision[:12]+'.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, (data, mode) in sorted(files.items()):
            item = zipfile.ZipInfo(name, EPOCH)
            item.create_system = 3
            item.external_attr = (0o100000 | mode) << 16
            item.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    digest = sha256(archive.read_bytes())
    (output/(archive.name+'.sha256')).write_text(digest+'  '+archive.name+'\n')
    (output/'build-manifest.json').write_bytes(manifest_bytes)
    print(json.dumps({'archive': str(archive), 'sha256': digest, 'files': len(files)}))
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--recorder', type=Path, required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--build-report', type=Path, required=True)
    args = parser.parse_args()
    package(args.module, args.output, args.recorder, args.revision, args.build_report)
