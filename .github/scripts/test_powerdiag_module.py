#!/usr/bin/env python3
"""Host fixtures only: never read /dev/kmsg, device proc/sys, or Android paths."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "modules/powerdiag"
ID = "893a1363-5e34-4281-a33b-6c11b6df3d0f"


def private_mkdir(path):
    path.mkdir(parents=True, exist_ok=True)
    path.chmod(0o700)


class ShellFixtures(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.proc = self.base / "proc"
        self.sys = self.base / "sys"
        self.data = self.base / "data"
        self.run = self.base / "run"
        private_mkdir(self.proc / "sys/kernel/random")
        private_mkdir(self.sys / "fs/pstore")
        (self.proc / "sys/kernel/random/boot_id").write_text(ID + "\n")
        (self.proc / "uptime").write_text("12.000 19.000\n")
        (self.proc / "version").write_text("fixture kernel\n")
        self.bb = self.base / "busybox"
        self.bb.write_text('#!/bin/sh\nexec "$@"\n')
        self.bb.chmod(0o700)
        self.env = dict(os.environ, PD_BB=str(self.bb), PD_DATA=str(self.data),
                        PD_RUN=str(self.run), PD_PROC=str(self.proc), PD_SYS=str(self.sys))

    def tearDown(self):
        self.tmp.cleanup()

    def shell(self, body, check=True):
        return subprocess.run(["/bin/sh", "-c", '. "$1"\n' + body, "fixture", str(MODULE / "lib.sh")],
                              env=self.env, text=True, capture_output=True, check=check)

    @property
    def boot(self):
        return self.data / "boots" / ID

    def test_shell_syntax(self):
        for path in MODULE.glob("*.sh"):
            subprocess.run(["/bin/sh", "-n", str(path)], check=True, capture_output=True)

    def test_boot_isolation_and_no_overwrite(self):
        self.shell('pd_init && pd_identity early')
        original = (self.boot / "identity.txt").read_bytes()
        self.shell('pd_init && pd_identity later')
        self.assertEqual(original, (self.boot / "identity.txt").read_bytes())
        next_id = "aaaaaaaa-1111-2222-3333-444444444444"
        (self.proc / "sys/kernel/random/boot_id").write_text(next_id)
        self.shell('pd_init && pd_identity next')
        self.assertIn(next_id, (self.data / "boots" / next_id / "identity.txt").read_text())
        self.assertEqual(original, (self.boot / "identity.txt").read_bytes())
        self.assertEqual(self.boot.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.boot / "identity.txt").stat().st_mode & 0o777, 0o600)

    def test_invalid_boot_ids_never_create_store(self):
        for value in ("../outside", "-----------------a------------------", "A" * 36, "0" * 36):
            with self.subTest(value=value):
                (self.proc / "sys/kernel/random/boot_id").write_text(value)
                self.assertNotEqual(self.shell('pd_init', check=False).returncode, 0)
                self.assertFalse(self.data.exists())

    def test_capacity_stops_without_deletion(self):
        for index in range(8):
            value = f"00000000-0000-0000-0000-{index:012x}"
            (self.proc / "sys/kernel/random/boot_id").write_text(value)
            self.shell('pd_init && pd_identity early')
        before = {p: p.read_bytes() for p in (self.data / "boots").glob("*/identity.txt")}
        (self.proc / "sys/kernel/random/boot_id").write_text(ID)
        self.assertEqual(self.shell('pd_init', check=False).returncode, 2)
        self.assertEqual(len(list((self.data / "boots").iterdir())), 8)
        self.assertTrue((self.data / "CAPTURE_FULL").exists())
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)

    def test_rejects_symlink_and_nonprivate_existing_data(self):
        outside = self.base / "outside"
        private_mkdir(outside)
        self.data.symlink_to(outside, target_is_directory=True)
        self.assertNotEqual(self.shell('pd_init', check=False).returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])
        self.data.unlink()
        self.data.mkdir(mode=0o755)
        self.assertNotEqual(self.shell('pd_init', check=False).returncode, 0)
        self.assertEqual(self.data.stat().st_mode & 0o777, 0o755)

    def test_pstore_caps_across_disappearing_sources_and_retry(self):
        pstore = self.sys / "fs/pstore"
        for index in range(4):
            (pstore / f"dmesg-ramoops-{index}").write_bytes(bytes([65 + index]) * (3 * 1024 * 1024))
        self.shell('pd_init && pd_pstore')
        captured = self.boot / "pstore"
        self.assertEqual(sum(p.stat().st_size for p in captured.iterdir()), 6 * 1024 * 1024)
        self.assertTrue(all(p.stat().st_size <= 2 * 1024 * 1024 for p in captured.iterdir()))
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in captured.iterdir()}
        # Mimic Android consuming its own pstore files after our first capture.
        for path in pstore.iterdir():
            path.unlink()
        (pstore / "new-record").write_bytes(b"new evidence")
        self.shell('pd_init && pd_pstore')
        self.assertEqual(before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in captured.iterdir()})
        self.assertIn("pstore_capture_cap_reached", (self.boot / "status.txt").read_text())

    def test_empty_early_retry_fills_missing_but_retains_first_capture(self):
        self.shell('pd_init && pd_stage_lock early && pd_pstore')
        source = self.sys / "fs/pstore/console-ramoops-0"
        source.write_bytes(b"earliest accessible console")
        self.shell('pd_init && pd_pstore')
        source.write_bytes(b"changed after first copy")
        self.shell('pd_init && pd_pstore')
        self.assertEqual((self.boot / "pstore/console-ramoops-0").read_bytes(), b"earliest accessible console")
        self.assertTrue(source.exists())

    def test_pstore_rejects_symlink_and_caps_number(self):
        pstore = self.sys / "fs/pstore"
        (pstore / "bad-link").symlink_to(self.proc / "version")
        (pstore / "bad name").write_text("skip")
        for index in range(25):
            (pstore / f"record-{index:02}").write_text("x")
        self.shell('pd_init && pd_pstore')
        self.assertEqual(len(list((self.boot / "pstore").iterdir())), 16)
        self.assertFalse((self.boot / "pstore/bad-link").exists())
        self.assertFalse((self.boot / "pstore/bad name").exists())

    def test_interrupted_pstore_copy_is_preserved_and_retried_within_quota(self):
        self.shell('pd_init')
        private_mkdir(self.boot / "pstore")
        partial = self.boot / "pstore/dmesg-ramoops-0.partial"
        partial.write_bytes(b"first partial bytes")
        source = self.sys / "fs/pstore/dmesg-ramoops-0"
        source.write_bytes(b"complete recovered panic record")
        self.shell('pd_init && pd_pstore')
        self.assertEqual(partial.read_bytes(), b"first partial bytes")
        self.assertEqual((self.boot / "pstore/dmesg-ramoops-0").read_bytes(), source.read_bytes())
        self.assertFalse((self.boot / "pstore/dmesg-ramoops-0.partial-2").exists())
        self.assertLessEqual(sum(p.stat().st_size for p in (self.boot / "pstore").iterdir()), 6 * 1024 * 1024)

    def test_pstore_pass_lock_is_nonblocking_and_inherited_by_reader(self):
        source = self.sys / "fs/pstore/slow-record"
        source.write_bytes(b"bounded record")
        marker = self.base / "reader-has-lock"
        self.bb.write_text(
            '#!/bin/sh\n'
            'if [ "$1" = head ] && [ "$4" = "$PD_SYS/fs/pstore/slow-record" ]; then\n'
            '  flock -n 9 || exit 93\n'
            '  printf inherited > "$PD_TEST_MARKER"\n'
            '  sleep 1\n'
            'fi\n'
            'exec "$@"\n')
        self.env["PD_TEST_MARKER"] = str(marker)
        proc = subprocess.Popen(["/bin/sh", "-c", '. "$1"; pd_init && pd_pstore',
                                 "fixture", str(MODULE / "lib.sh")], env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 3
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(marker.exists(), "head must inherit the locked descriptor")
            start = time.monotonic()
            self.shell('pd_init && pd_pstore')
            self.assertLess(time.monotonic() - start, 0.8)
            self.assertIn("pstore_capture_busy", (self.boot / "status.txt").read_text())
            proc.communicate(timeout=3)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual((self.boot / "pstore/slow-record").read_bytes(), source.read_bytes())
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()

    def test_missing_source_and_command_timeout_are_recorded(self):
        self.shell('pd_init; pd_copy "$PD_PROC/no-file" "$PD_BOOT/missing" 10; '
                   'pd_command "$PD_BOOT/timed.txt" 20 1 /bin/sh -c "printf start; sleep 4"')
        self.assertFalse((self.boot / "missing").exists())
        self.assertEqual((self.boot / "timed.txt").read_text(), "start")
        self.assertIn("exit=124", (self.boot / "status.txt").read_text())

    def test_status_and_command_output_bounded(self):
        self.shell('pd_init; PD_STATUS_MAX=80; pd_status "abcdefghijklmnopqrstuvwxyz"; '
                   'pd_status "abcdefghijklmnopqrstuvwxyz"; pd_status "abcdefghijklmnopqrstuvwxyz"; '
                   'pd_status "ignored"; pd_command "$PD_BOOT/large" 1024 2 /bin/sh -c "yes x"')
        self.assertLessEqual((self.boot / "status.txt").stat().st_size, 80)
        self.assertEqual((self.boot / "large").stat().st_size, 1024)


class NativeFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.build.name) / "recorder-test"
        cls.production = Path(cls.build.name) / "recorder-production"
        compiler = os.environ.get("CC", "cc")
        flags = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
        source = str(MODULE / "native/powerdiag-recorder.c")
        subprocess.run([compiler, *flags, "-DPOWERDIAG_TEST", source, "-o", str(cls.binary)], check=True)
        subprocess.run([compiler, *flags, source, "-o", str(cls.production)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.boot = self.base / "data/boots" / ID
        private_mkdir(self.boot)
        marker = self.boot / ".powerdiag-format"
        marker.write_text("powerdiag-v1\n")
        marker.chmod(0o600)
        self.input = self.base / "records.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def run_fixture(self, lines, env=None, check=True):
        self.input.write_text("\n".join(lines) + "\n")
        return subprocess.run([str(self.binary), "--fixture", str(self.input), str(self.boot)],
                              check=check, text=True, capture_output=True,
                              env=dict(os.environ, **(env or {})))

    def events(self):
        return sorted((self.boot / "events").glob("event-*.txt"))

    @staticmethod
    def record(message, priority=3, sequence=1):
        return f"{priority},{sequence},900000,-;{message}"

    def test_nonerror_and_malformed_records_are_not_persisted(self):
        self.run_fixture(["broken", self.record("PM: suspend entry (s2idle)", 6),
                          self.record("Abort: Pending Wakeup Sources: [timerfd]", 6),
                          self.record("debug: normal status", 6),
                          self.record("address resolution failed", 6)])
        self.assertEqual(self.events(), [])

    def test_classification_context_and_overrun_metadata(self):
        self.run_fixture([self.record("PM: suspend entry (s2idle)", 6), "@EPIPE",
                          self.record("rpmh: timeout waiting for AOP"), "@QUIET"])
        self.assertEqual(len(self.events()), 1)
        text = self.events()[0].read_text()
        self.assertIn("category=power_fabric", text)
        self.assertIn("kmsg_overruns=1", text)
        self.assertIn("PM: suspend entry", text)
        self.assertIn("capture_boottime=", text)
        self.assertIn("900000,-;rpmh:", text)

    def test_repeating_regulator_noise_does_not_consume_event_cap(self):
        lines = []
        for _ in range(100):
            lines += [self.record("Regulator alarm during runtime: name=pmr_nalojr_l6"), "@QUIET"]
        lines += [self.record("Kernel panic - not syncing: fatal"), "@QUIET"]
        self.run_fixture(lines)
        self.assertEqual(len(self.events()), 2)
        self.assertIn("category=regulator_alarm", self.events()[0].read_text())
        self.assertIn("category=panic_oops", self.events()[1].read_text())

    def test_per_category_budget(self):
        lines = []
        for _ in range(30):
            lines += [self.record("unclassified error"), "@QUIET"]
        lines += [self.record("watchdog bark timeout"), "@QUIET"]
        self.run_fixture(lines)
        self.assertEqual(len(self.events()), 5)
        self.assertIn("category=watchdog_rcu", self.events()[-1].read_text())

    def test_panic_during_noisy_tail_is_its_own_durable_trigger(self):
        self.run_fixture([self.record("Regulator alarm during runtime"),
                          self.record("Kernel panic - not syncing"), "@QUIET"])
        self.assertEqual(len(self.events()), 2)
        self.assertIn("category=panic_oops", self.events()[1].read_text())
        status = (self.boot / "events/recorder-status.txt").read_text()
        self.assertEqual(status.count("event_trigger_fdatasync_ok"), 2)

    def test_event_bytes_tail_and_private_permissions(self):
        lines = [self.record("context " + "a" * 500, 6, i) for i in range(50)]
        lines += [self.record("Kernel panic " + "b" * 20000)]
        lines += [self.record("stack " + "c" * 20000, 6, i + 100) for i in range(20)]
        self.run_fixture(lines)
        self.assertTrue(self.events())
        self.assertTrue(all(p.stat().st_size <= 16384 for p in self.events()))
        self.assertTrue(all((p.stat().st_mode & 0o777) == 0o600 for p in self.events()))
        text = self.events()[0].read_text()
        self.assertIn("following context", text)
        self.assertIn("stack c", text)
        self.assertEqual((self.boot / "events").stat().st_mode & 0o777, 0o700)

    def test_global_cap_is_preserved_across_restarts_without_overwrite(self):
        messages = ["remoteproc crashed",
                    "rpmh timeout", "reboot: Power down", "Regulator alarm during runtime", "generic error"]
        lines = []
        for _ in range(6):
            for message in messages:
                lines += [self.record(message), "@QUIET"]
        for _ in range(3):
            lines += [self.record("Kernel panic - not syncing"), "@QUIET",
                      self.record("watchdog bark"), "@QUIET"]
        self.run_fixture(lines)
        self.assertEqual(len(self.events()), 16)
        self.assertEqual(sum("category=panic_oops" in p.read_text() for p in self.events()), 3)
        self.assertEqual(sum("category=watchdog_rcu" in p.read_text() for p in self.events()), 3)
        before = {p.name: p.read_bytes() for p in self.events()}
        self.run_fixture(lines)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.events()})
        self.assertIn("EVENT_CAP_REACHED", (self.boot / "events/recorder-status.txt").read_text())

    def test_existing_event_symlink_not_followed(self):
        private_mkdir(self.boot / "events")
        target = self.base / "protected"
        target.write_text("retain me")
        (self.boot / "events/event-00.txt").symlink_to(target)
        self.run_fixture([self.record("Kernel panic"), "@QUIET"])
        self.assertEqual(target.read_text(), "retain me")
        self.assertTrue((self.boot / "events/event-01.txt").exists())

    def test_unsafe_boot_directory_rejected(self):
        self.boot.chmod(0o755)
        self.assertNotEqual(self.run_fixture([], check=False).returncode, 0)
        self.assertFalse((self.boot / "events").exists())

    def test_sync_failure_is_reported_without_claiming_durability(self):
        self.run_fixture([self.record("Kernel panic"), "@QUIET"],
                         env={"POWERDIAG_TEST_SYNC_FAIL": "1"})
        status = (self.boot / "events/recorder-status.txt").read_text()
        self.assertIn("fdatasync_or_directory_fsync_failed", status)
        self.assertNotIn("event_trigger_fdatasync_ok", status)

    def test_snapshot_seal_and_symlink_refusal(self):
        file = self.boot / "dmesg.txt"
        file.write_text("test evidence")
        file.chmod(0o600)
        subprocess.run([str(self.binary), "--seal", str(self.boot)], check=True)
        self.assertIn("parent_directories_ok", (self.boot / "snapshot-sync.txt").read_text())
        target = self.base / "outside"
        target.write_text("untouched")
        (self.boot / "unexpected-link").symlink_to(target)
        result = subprocess.run([str(self.binary), "--seal", str(self.boot)])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_text(), "untouched")

    def test_production_binary_has_no_fixture_entrypoint(self):
        self.input.write_text(self.record("Kernel panic"))
        result = subprocess.run([str(self.production), "--fixture", str(self.input), str(self.boot)],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.boot / "events").exists())


if __name__ == "__main__":
    unittest.main()
