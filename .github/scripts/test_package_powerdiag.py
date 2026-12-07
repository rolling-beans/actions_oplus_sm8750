import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile

import package_powerdiag as p


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.module = self.root/'module'
        for name in p.REQUIRED:
            path = self.module/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture '+name+'\n')
        # NONEXECUTABLE parser fixture: only the ELF metadata being validated
        # is present; this is never run and is not an Android build artifact.
        data = bytearray(256)
        data[:7] = b'\x7fELF\x02\x01\x01'
        struct.pack_into('<HH', data, 16, 3, 183)
        struct.pack_into('<Q', data, 32, 64)
        struct.pack_into('<HH', data, 54, 56, 1)
        interpreter = b'/system/bin/linker64\x00'
        struct.pack_into('<IIQQQQQQ', data, 64, 3, 4, 192, 0, 0, len(interpreter), len(interpreter), 1)
        data[192:192+len(interpreter)] = interpreter
        self.recorder = self.root/'NONEXECUTABLE-ELF-FIXTURE'
        self.recorder.write_bytes(data)
        self.revision = 'a'*40

    def package(self, name='out', report=None):
        return p.package(self.module, self.root/name, self.recorder, self.revision, report)

    def test_deterministic_zip_and_modes(self):
        a = self.package('one').read_bytes()
        for path in self.module.rglob('*'):
            os.utime(path, (1800000000, 1800000000))
        out = self.package('two')
        self.assertEqual(a, out.read_bytes())
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.testzip(), None)
            self.assertEqual(z.getinfo('bin/powerdiag-recorder').external_attr >> 16, 0o100755)
            self.assertEqual(z.getinfo('module.prop').external_attr >> 16, 0o100644)
            self.assertEqual(z.getinfo('service.sh').external_attr >> 16, 0o100755)
            manifest = json.loads(z.read('build-manifest.json'))
            self.assertEqual(manifest['source_commit'], self.revision)
            for name, info in manifest['files'].items():
                self.assertEqual(p.sha256(z.read(name)), info['sha256'])

    def test_host_binary_rejected(self):
        data = bytearray(self.recorder.read_bytes())
        struct.pack_into('<H', data, 18, 62)  # EM_X86_64
        self.recorder.write_bytes(data)
        with self.assertRaisesRegex(ValueError, 'AArch64'):
            self.package()

    def test_linux_interpreter_rejected(self):
        self.recorder.write_bytes(self.recorder.read_bytes().replace(b'/system/bin/linker64', b'/linuxxx/bin/ld.so64'))
        with self.assertRaisesRegex(ValueError, 'Android 64-bit linker'):
            self.package()

    def test_broken_program_headers_rejected(self):
        data = bytearray(self.recorder.read_bytes())
        struct.pack_into('<Q', data, 32, 250)
        self.recorder.write_bytes(data)
        with self.assertRaisesRegex(ValueError, 'program headers'):
            self.package()

    def test_symlink_input_rejected(self):
        (self.module/'leak').symlink_to(self.recorder)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.package()

    def test_generated_binary_in_source_rejected(self):
        (self.module/'bin').mkdir()
        (self.module/'bin/old-recorder').write_text('stale')
        with self.assertRaisesRegex(ValueError, 'generated/private'):
            self.package()

    def test_stray_host_fixture_rejected(self):
        (self.module/'host-recorder-test').write_bytes(self.recorder.read_bytes())
        with self.assertRaisesRegex(ValueError, 'unreviewed module source'):
            self.package()

    def test_binary_disguised_as_source_rejected(self):
        (self.module/'service.sh').write_bytes(self.recorder.read_bytes())
        with self.assertRaisesRegex(ValueError, 'binary data in module source'):
            self.package()

    def test_missing_install_hook_rejected(self):
        (self.module/'customize.sh').unlink()
        with self.assertRaisesRegex(ValueError, 'missing module files'):
            self.package()

    def test_stale_source_build_report_rejected(self):
        report = self.root/'report.json'
        report.write_text(json.dumps({'binary_sha256': p.sha256(self.recorder.read_bytes()),
            'source_sha256': '0'*64, 'ndk_revision': '27.2.12479018',
            'target': 'aarch64-linux-android26'}))
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.package(report=report)

    def test_full_revision_required(self):
        self.revision = 'main'
        with self.assertRaisesRegex(ValueError, 'full source commit'):
            self.package()


if __name__ == '__main__':
    unittest.main()
