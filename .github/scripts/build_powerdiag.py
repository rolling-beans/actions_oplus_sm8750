#!/usr/bin/env python3
"""Build the small Android recorder with an explicit, pinned official NDK."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

NDK_REVISION = '27.2.12479018'  # Android NDK r27c


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def build(source, output, ndk):
    source, output, ndk = source.resolve(), output.resolve(), ndk.resolve()
    props = dict(line.split('=', 1) for line in (ndk/'source.properties').read_text().splitlines() if '=' in line)
    if {k.strip():v.strip() for k,v in props.items()}.get('Pkg.Revision') != NDK_REVISION:
        raise ValueError('expected official Android NDK ' + NDK_REVISION)
    compiler = ndk/'toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android26-clang'
    output.mkdir(parents=True, exist_ok=True)
    binary = output/'powerdiag-recorder'
    args = [str(compiler), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
            '-fPIE', '-pie', '-Wl,-z,relro,-z,now', '-Wl,--build-id=sha1',
            '-ffile-prefix-map='+str(source.parent)+'=powerdiag/native',
            '-fdebug-prefix-map='+str(source.parent)+'=powerdiag/native',
            str(source), '-o', str(binary)]
    env = dict(os.environ, LC_ALL='C', SOURCE_DATE_EPOCH='0')
    version = subprocess.check_output([str(compiler), '--version'], env=env, text=True)
    subprocess.run(args, env=env, check=True, timeout=120)
    binary.chmod(0o755)
    from package_powerdiag import validate_recorder
    validate_recorder(binary)
    report = {
        'schema': 1, 'ndk_revision': NDK_REVISION, 'target': 'aarch64-linux-android26',
        'compiler': version.replace(str(ndk), '<NDK>'),
        'compiler_sha256': digest(compiler.parent/'clang'),
        'compiler_wrapper_sha256': digest(compiler),
        'source_sha256': digest(source),
        'binary_sha256': digest(binary),
        'flags': [x.replace(str(source.parent), 'powerdiag/native') for x in args[1:-3]],
        'boot_tested': False,
    }
    (output/'recorder-build.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'binary': str(binary), 'sha256': report['binary_sha256'], 'ndk': NDK_REVISION}))
    return binary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--ndk', required=True, type=Path)
    args = parser.parse_args()
    build(args.source, args.output, args.ndk)
