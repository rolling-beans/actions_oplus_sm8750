#!/usr/bin/env python3
"""Read only. Compare a completed Actions run against #357 with no flash or device access.
Input: directories containing diag.zip, versions.zip, package.zip as downloaded from Actions.
"""
from pathlib import Path, PurePosixPath
import hashlib, gzip, io, json, stat, struct, sys, tempfile, zipfile, re

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
root, base, run = map(Path, sys.argv[1:])
sys.path.insert(0, str(root.resolve() / '.github/scripts'))
import dodge_production as gate

prod = gate.prod
sha = lambda b: hashlib.sha256(b).hexdigest()
pins = {
    "diag.zip": "094a518f76b8de02777bc73be34bd2f803a3885ded1ff31ca6732e2adb1ad3ca",
    "versions.zip": "55cd03d7df0aa6c7973faaee5dd836e706cb14307ce71194cdcd6e04cfe00b86",
    "package.zip": "d12063a231def87ccea85371a01609738b15f031e57c906057d14df588fe4658",
}
for fn, digest in pins.items():
    assert prod.digest(base / fn) == digest
prior = base.resolve() == run.resolve()
if not prior:
    current_pins = {
        "diag.zip": "7d67900589f1f869e24f108f279626853707d698f08761bec6d7b1209ce0c91e",
        "versions.zip": "b56f7785fa48ec10403260f3f46a218c7a9d786c6b0f42cb79bc49d52333ac74",
        "package.zip": "395881c473fd0338c473c349287da68217613665f64169c9f13978d1f556aae4",
    }
    for fn, digest in current_pins.items():
        assert prod.digest(run / fn) == digest
commit = '4d876c3e53c6e8460bc555b43a7e39a39cb71753' if prior else '48673e662fceeb4dc0f1b884fe3bd8f53023efe9'
ref = gate.reference() if prior else gate.build_reference()


def archive(path):
    z = zipfile.ZipFile(path)
    assert len(set(z.namelist())) == len(z.namelist())
    assert sum(i.file_size for i in z.infolist()) < 512*1024*1024
    for i in z.infolist():
        p = PurePosixPath(i.filename)
        assert not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename
        assert not stat.S_ISLNK(i.external_attr >> 16)
    assert z.testzip() is None
    return z


def fetch(arc, key):
    name, = [p for p in arc.namelist() if p.endswith('/'+key) or p==key]
    return arc.read(name)


def prepared(arc):
    payload = gzip.decompress(fetch(arc, "production-evidence/prepared-files.jsonl.gz"))
    metadata = json.loads(fetch(arc, "production-evidence/prepared-manifest.json"))
    entries = {p:(mode, checksum) for mode,checksum,p in map(json.loads,payload.splitlines())}
    assert metadata['sha256_uncompressed'] == sha(payload) and metadata['entries'] == len(entries)
    return entries


def unwrap(path):
    outer = archive(path / 'package.zip')
    name, = outer.namelist()
    assert name.startswith('AnyKernel3_') and name.endswith('.zip')
    raw = outer.read(name)
    return name, raw, archive(io.BytesIO(raw))


name, raw, package = unwrap(run)
_, _, old_package = unwrap(base)
assert set(old_package.namelist()) == set(package.namelist())
akdelta = sorted(p for p in package.namelist() if package.read(p)!=old_package.read(p))
assert akdelta == ([] if prior else ['Image', 'Image.sha256'])
image = package.read('Image')
assert package.read('Image.sha256').decode().split() == [sha(image), 'Image']
assert image[56:60] == b'ARMd' and len(image)+2*4096 < 100663296
assert package.read('anykernel.sh') == (root / 'patches/dodge-6.6.164/anykernel.sh').read_bytes()
versions = archive(run / 'versions.zip')
assert versions.read('ak3-zip.sha256').decode().split()[0] == sha(raw)
manifest = json.loads(versions.read('ak3-files.json'))
assert len(manifest) == 5 and all(sha(package.read(n)) == h for n,h in manifest.items())
diag, old_diag = archive(run/'diag.zip'), archive(base/'diag.zip')
get = lambda n: json.loads(fetch(diag, 'production-evidence/'+n+'.json'))
preflight, linked = get('preflight'), get('linked-report')
assert preflight['status']=='PREFLIGHT_PASS' and linked['status']=='PASS_DODGE_164_356'
assert len(preflight['checks'])==30 and len(linked['checks'])==60
assert all(v is True for r in (preflight,linked) for v in r['checks'].values())
assert preflight['checks']['exact_356_config' if prior else 'exact_recovery_config']
assert linked['boot_tested'] is False and linked['image_sha256']==sha(image)
sel = get('selection')
assert sel['reviewed_default'] and sel['inputs']['baseband_guard'] and not sel['inputs']['github_release']
assert not sel['inputs']['ksumi_lkm']
assert get('series')==gate.load(gate.dodge_series.MANIFEST)
now, old = prepared(diag), prepared(old_diag)
changes=sorted(p for p in set(old)|set(now) if old.get(p)!=now.get(p))
assert all(now[p][1]==h for p,h in ref['sources'].items())
assert not any(re.search('(^|/)(kpm([./_]|$)|kernelpatch)',p,re.I) for p in now)
b = fetch(diag, 'experiment-evidence/vmlinux.btf')
assert image.count(b) == 1
cfg = fetch(diag, 'kout/.config')
assert cfg == fetch(diag,'production-evidence/embedded.config') == fetch(diag,'resolved-kernel.config')
assert sha(cfg) == ref['config_raw_sha256']
with tempfile.TemporaryDirectory() as tmp:
    path, conf, orig = [Path(tmp)/s for s in ('Image','trial','old')]
    path.write_bytes(image)
    conf.write_bytes(cfg)
    orig.write_bytes(fetch(old_diag, 'kout/.config'))
    assert prod.embedded_config(path)==cfg
    if not prior:
        assert gate.exact_config(conf,ref)
    before, after = prod.config(orig), prod.config(conf)
    assert len(before)==6366 and before.keys()==after.keys()
    delta={k:[before[k],after[k]] for k in before if before[k]!=after[k]}
    assert delta == ({} if prior else {'CONFIG_BBG_BLOCK_RECOVERY':['y','n']})
    assert 'baseband_guard' in after['CONFIG_LSM'] and after['CONFIG_BBG']=='y'
    assert after['CONFIG_BBG_BLOCK_BOOT']=='n' and 'CONFIG_KPM' not in after
sym = fetch(diag,'kout/vmlinux.symvers')
assert sha(sym)==ref['symvers_raw_sha256'] and len(sym.splitlines())==17555
v = json.loads(versions.read('dependency-versions-final.json'))
assert v['workflow_commit']==commit and {k:w for k,w in v.items() if k!='installer'} == get('dependency-versions-final')
oldv=json.loads(fetch(old_diag,'production-evidence/dependency-versions-final.json'))
sources = {k:o['commit'] for k,o in v['dynamic'].items()}
assert sources.keys()==oldv['dynamic'].keys() and len(sources)==6
diff = [k for k in sources if sources[k]!=oldv['dynamic'][k]['commit']]
context = get('susfs-context')
oldctx = json.loads(fetch(old_diag, 'production-evidence/susfs-context.json'))
assert context['reverse_checked'] and context['payload_identical']
assert all(context[k] == oldctx[k] for k in ('source_sha256', 'adapted_sha256'))
zram = get('zram-provider')
groups=get('kmi-13.2') | {'without_rom_pair':zram['if_both_denied']}
results={name:[row['n'],len(row['missing']),len(row['wrong']),len(row['overlap'])] for name,row in groups.items()}
assert results == {'dlkm':[593,0,0,11], 'vendor_boot':[399,0,0,0], 'without_rom_pair':[591,0,0,0]}
assert zram['builtin_paths_ok'] and zram['raw_expected_only'] and zram['zs_gpl_crc_ok']
assert all(n=='zsmalloc.ko' and equal for _,n,equal in zram['raw_overlap'])
out=dict(workflow_commit=commit, package=name, package_sha256=sha(raw), package_bytes=len(raw),
         image_sha256=sha(image), image_bytes=len(image), arm64_size=struct.unpack_from('<Q',image,16)[0],
         config_sha256=sha(cfg), config_delta=delta, symvers_sha256=sha(sym), exports=17555,
         btf_sha256=sha(b), btf_byte_equal=b==fetch(old_diag,'experiment-evidence/vmlinux.btf'),
         preflight_passed=len(preflight['checks']), linked_passed=len(linked['checks']),
         kmi=results, dynamic=sources, dynamic_delta=diff,
         bakasu=v['dynamic']['bakasu']['actual_driver_version_code'],
         nomount=v['dynamic']['nomount']['source_driver_version'], installer=v['installer']['commit'],
         susfs_version=v['dynamic']['susfs']['source_version'], susfs_patch_equal=True,
         package_delta=akdelta, prepared_delta=changes, boot_tested=False)
print(json.dumps(out,indent=2))
