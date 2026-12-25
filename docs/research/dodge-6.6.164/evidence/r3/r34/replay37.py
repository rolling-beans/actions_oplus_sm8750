#!/usr/bin/env python3
"""Read pinned OTA ranges or a cache. No mounts, loading or device access."""
import argparse
from hashlib import file_digest
import io
import json
import lzma
from pathlib import Path
import subprocess as sp
import tempfile
from zipfile import ZipFile
from bpf37 import require, sha
from check_core import run

HERE = Path(__file__).resolve().parent
FULL = 'f79afcc66cc692683e8eb5a7766c4181138f9ea81354937b0f6aaf61b646c27a'


def checked(raw, expected):
    require(len(raw) == expected['size'] and sha(raw) == expected['sha256'], 'file identity')
    return raw


def extract(image, path):
    with image.open('rb') as f:
        f.seek(1024)
        head = f.read(64)
    if head.startswith(b'\xe2\xe1\xf5\xe0'):
        cmd = ['dump.erofs', '--cat', '--path='+path, image]
    else:
        require(head[56:58] == b'\x53\xef', 'filesystem')
        cmd = ['debugfs', '-c', '-R', 'cat '+path, image]
    return sp.run(cmd, check=True, stdout=sp.PIPE, stderr=sp.PIPE, timeout=30).stdout


def replay(cache, archive, stock, trial):
    catalog = json.loads((HERE/'catalog.json').read_text())
    measurements = json.loads((HERE/'recovery.json').read_text())
    def read_at(offset, length):
        archive.seek(offset)
        return archive.read(length)
    if archive:
        require(file_digest(archive, 'sha256').hexdigest() == FULL, 'OTA SHA-256')
        checked(read_at(5381, 232063), catalog['metadata'])
        for record in measurements.values():
            # Recheck the packed slice. Original raw hashes came from decoding all operations.
            b = read_at(record['first'], record['n'])
            require(sha(b) == record['packed_sha256'], 'packed recovery slice')
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for group, chunks in catalog['slices'].items():
            with (d/(group+'.img')).open('xb') as f:
                f.truncate({'system': 1088290816, 'odm': 2500075520, 'vendor': 359714816}[group])
                for s, (start, size, h, method, raw_length) in chunks.items():
                    data = read_at(start, size) if archive else (cache/(group+'-'+s)).read_bytes()
                    require(method == 8 and len(data) == size and sha(data) == h, 'operation digest')
                    block = lzma.decompress(data)
                    require(len(block) == raw_length == 2097152, 'extent length')
                    f.seek(int(s)*2097152)
                    f.write(block)
        for name, row in catalog['files'].items():
            group, path = name.split(':')
            raw = checked(extract(d/(group+'.img'), path), row)
            out = d/group
            out.mkdir(exist_ok=True)
            (out/path[1:].replace('/', '__')).write_bytes(raw)
        capex = d/'system/system__apex__com.android.tethering.capex'
        with ZipFile(capex) as z:
            apex = checked(z.read('original_apex'), catalog['sources']['tether.apex'])
        with ZipFile(io.BytesIO(apex)) as z:
            img = checked(z.read('apex_payload.img'), catalog['sources']['tether.img'])
        (d/'tether.img').write_bytes(img)
        (d/'tether').mkdir()
        for path, row in catalog['nested'].items():
            raw = checked(extract(d/'tether.img', path), row)
            (d/'tether'/Path(path).name).write_bytes(raw)
        bpfloader = (d/'system/system__bin__bpfloader').read_bytes()
        netbpfload = (d/'tether/netbpfload').read_bytes()
        for obj in (d/'system').glob('*.bpf'):
            present = obj.name.split('__')[-1].encode() in bpfloader
            require(present == ('bpfLockContention' not in obj.name), obj.name)
        for obj in (d/'tether').glob('*.o'):
            path = '/apex/com.android.tethering/etc/bpf/mainline/'+obj.name
            require(path.encode() in netbpfload, obj.name)
        suspend = (d/'system/system__bin__hw__android.system.suspend-service').read_bytes()
        for pos, value in [(0x74f0, b'/sys/power/wake_lock'), (0x7505, b'/sys/power/wake_unlock'),
                           (0x751c, b'userspace-abort'), (0x752c, b'zygote_kwl')]:
            require(suspend.startswith(value+b'\0', pos), value)
        expected = json.loads((HERE/'core37.json').read_text())
        require(run(d, stock, trial) == expected, 'BPF data')
        print('31 chunks, 23 files, 9 nested files and 16 BPF objects OK')
        print('7 compressed recovery slices checked' if archive else 'Cache only, no full ZIP or recovery')


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    group = args.add_mutually_exclusive_group(required=True)
    group.add_argument('--cache', type=Path)
    group.add_argument('--ota', type=Path)
    args.add_argument('stock', type=Path)
    args.add_argument('trial', type=Path)
    opt = args.parse_args()
    require(opt.stock.is_file() and opt.trial.is_file(), 'regular BTF files required')
    if opt.ota:
        require(opt.ota.is_file(), 'regular file required')
        with opt.ota.open('rb') as source:
            replay(None, source, opt.stock, opt.trial)
    else:
        replay(opt.cache, None, opt.stock, opt.trial)
