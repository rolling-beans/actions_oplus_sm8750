#!/usr/bin/env python3
"""Read the pinned #357 Image using an existing checkout of #357 CI. Build no kernels and edit no contracts.
Usage: python3 -B check.py REPO_ROOT Image
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
root, image = map(Path, sys.argv[1:])
sys.path.insert(0, str(root.resolve() / '.github/scripts'))
import dodge_production as gate

prod = gate.prod
assert not image.is_symlink() and image.is_file()
assert prod.digest(image) == 'ce9b84a562ae3a9e4b92d188eb3ccef77acfdd94ceb8ab9c33f1c205d0693f90'
ref = gate.reference()
raw = prod.embedded_config(image)
assert raw.count(b'CONFIG_BBG_BLOCK_RECOVERY=y\n') == 1
trial = raw.replace(b'CONFIG_BBG_BLOCK_RECOVERY=y\n', b'# CONFIG_BBG_BLOCK_RECOVERY is not set\n')
candidate = ref | dict(config_raw_sha256='ab0489527afa06f6dd6bd61351465f8e50c382f34dbc09465fc6fe0cb1767766',
                       config_canonical_sha256='ea23b4a40aef16ebfed0d80d156d33e4301fcf2d352199d3d9e2e03857f258d0')


def verdict(path, target):
    contract = gate.contract(target)
    choice = prod.select_inputs(contract, prod.read_contract()['default_inputs'])
    assert choice['reviewed_default']
    with contextlib.redirect_stdout(io.StringIO()):
        checks = prod.config_checks(contract, path, choice)
    return gate.exact_config(path, target), all(checks.values())


with tempfile.TemporaryDirectory() as work:
    old, new, bad = [Path(work) / x for x in ('old', 'new', 'bad')]
    old.write_bytes(raw)
    new.write_bytes(trial)
    a, b = prod.config(old), prod.config(new)
    assert set(a) == set(b) and len(b) == 6366
    assert [k for k in b if a[k] != b[k]] == ['CONFIG_BBG_BLOCK_RECOVERY']
    assert b['CONFIG_BBG'] == 'y' and b['CONFIG_BBG_BLOCK_BOOT'] == b['CONFIG_BBG_BLOCK_RECOVERY'] == 'n'
    assert 'baseband_guard' in b['CONFIG_LSM']
    for path, target, ok in [(old, ref, True), (new, ref, False), (new, candidate, True), (old, candidate, False)]:
        assert verdict(path, target) == (ok, ok)
    cases = [(b'# CONFIG_BBG_BLOCK_RECOVERY is not set\n', b''),
             (b'CONFIG_BBG=y', b'# CONFIG_BBG is not set'),
             (b'CONFIG_HZ=250', b'CONFIG_HZ=300'),
             (b'# CONFIG_BBG_BLOCK_BOOT is not set', b'CONFIG_BBG_BLOCK_BOOT=y'),
             (b'# CONFIG_ZRAM_WRITEBACK is not set', b'CONFIG_ZRAM_WRITEBACK=y')]
    for line, replacement in cases:
        assert trial.count(line) == 1
        bad.write_bytes(trial.replace(line, replacement))
        assert verdict(bad, candidate) == (False, False)
    assert gate.reference() == ref
    print(json.dumps(dict(records=len(b), raw_sha256=prod.digest(new), canonical_sha256=prod.canonical(b),
                          rejected_controls=len(cases), actual_kernel_build=False), indent=2))
