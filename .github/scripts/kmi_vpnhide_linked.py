#!/usr/bin/env python3
"""Check that the linked Image exports retain the verified object-level CRCs."""
import hashlib
import json
from pathlib import Path
import sys

from kmi_vpnhide_compare import collect


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    evidence, output = map(Path, sys.argv[1:3])
    earlier = json.loads((evidence / 'report.json').read_text())
    assert earlier['status'] == 'TARGET_CRC_RESTORED', 'Object comparison did not pass'
    data, errors, _ = collect(evidence)
    assert not errors, errors
    linked = {}
    for line in (output / 'vmlinux.symvers').read_text().splitlines():
        fields = line.split()
        assert len(fields) >= 4, line
        crc, name = fields[:2]
        assert name not in linked, name
        linked[name] = f'0x{int(crc, 16):08x}'
    wanted = data['lean']['exports']
    mismatches = {name: {'object': crc, 'linked': linked.get(name)}
                  for name, crc in wanted.items() if linked.get(name) != crc}
    image = output / 'arch/arm64/boot/Image'
    assert image.stat().st_size > 0
    config_equal = (output / '.config').read_bytes() == (evidence / 'lean/effective.config').read_bytes()
    result = {'schema_version': 1, 'status': 'PASS' if not mismatches and config_equal else 'FAIL',
              'linked_export_count': len(linked), 'checked_object_exports': len(wanted),
              'mismatches': mismatches, 'same_config_bytes': config_equal,
              'image_sha256': digest(image),
              'symvers_sha256': digest(output / 'vmlinux.symvers'),
              'config_sha256': digest(output / '.config'),
              'linked_image_built': True, 'private_module_imports_checked': False,
              'device_modified': False, 'module_loading_tested': False,
              'proves_structural_abi': False, 'proves_vpnhide_runtime_behavior': False}
    (evidence / 'linked-report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
