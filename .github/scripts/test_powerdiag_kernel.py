"""Guard, source-drift and host-C checks for the opt-in ramoops adapter.

Set POWERDIAG_KERNEL_SOURCE to a clean pinned kernel tree to additionally run
the adapter against the actual upstream sources. Normal tests require a host C
compiler; they compile the exact C helper inserted into the kernel.
"""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import powerdiag_kernel as p


# Small transformation fixtures are deliberately not accepted as real sources.
# Tests explicitly substitute their hashes; production hashes stay pinned.
FIXTURES = {
    "fs/pstore/ram.c": (
        "/* source fixture, not a kernel */\n" + p.PROBE_ANCHOR + "{\n"
        "\tramoops_parse_dt(pdev, pdata);\n" + p.CALL_ANCHOR +
        "\t    !pdata->pmsg_size))\n\t\treturn -EINVAL;\n}\n"
    ).encode(),
    "fs/pstore/Kconfig": b"config PSTORE_RAM\n\ttristate\n\nconfig PSTORE_ZONE\n\ttristate\n",
    p.DEFCONFIG: b"CONFIG_PRINTK=y\nCONFIG_PSTORE=y\n",
}


class SourceGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name, data in FIXTURES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        mocked = {name: p.git_blob(FIXTURES[name]) for name in p.SOURCE_BLOBS}
        self.addCleanup(patch.stopall)
        patch.object(p, "SOURCE_BLOBS", mocked).start()

    def contents(self):
        return {name: (self.root / name).read_bytes() for name in FIXTURES}

    def test_check_does_not_change_any_source_or_config(self):
        before = self.contents()
        report = p.apply(self.root, check_only=True)
        self.assertEqual(report["status"], "CHECKED_PATCHABLE")
        self.assertEqual(self.contents(), before)
        self.assertFalse(report["runtime_layout_verified"])

    def test_apply_and_verification_are_idempotent(self):
        self.assertEqual(p.apply(self.root)["status"], "APPLIED")
        first = self.contents()
        self.assertEqual(p.apply(self.root)["status"], "ALREADY_APPLIED")
        report = p.verify_source(self.root)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(self.contents(), first)
        for name in p.SOURCE_BLOBS:
            self.assertEqual(report["files"][name]["after_sha256"], p.sha256(first[name]))
        self.assertEqual(first[p.DEFCONFIG], FIXTURES[p.DEFCONFIG] + (p.SYMBOL + "=y\n").encode())

    def test_call_runs_after_platform_data_read_before_allocation(self):
        p.apply(self.root)
        code = (self.root / "fs/pstore/ram.c").read_text()
        probe = code[code.index(p.PROBE_ANCHOR):]
        self.assertLess(probe.index("ramoops_parse_dt("), probe.index(p.CALL))
        self.assertLess(probe.index(p.CALL), probe.index(p.CALL_ANCHOR))

    def test_source_verification_rejects_unpatched_tree(self):
        with self.assertRaisesRegex(ValueError, "patch is absent"):
            p.verify_source(self.root)

    def test_unknown_source_leaves_all_files_unchanged(self):
        path = self.root / "fs/pstore/Kconfig"
        path.write_bytes(path.read_bytes() + b"# unexpected upstream change\n")
        before = self.contents()
        with self.assertRaises(ValueError):
            p.apply(self.root)
        self.assertEqual(self.contents(), before)

    def test_partial_patch_is_rejected_without_writes(self):
        path = self.root / "fs/pstore/ram.c"
        path.write_bytes(p.transform("fs/pstore/ram.c", path.read_bytes()))
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "Partially patched"):
            p.apply(self.root)
        self.assertEqual(self.contents(), before)

    def test_tampered_helper_cannot_pass_verification(self):
        p.apply(self.root)
        path = self.root / "fs/pstore/ram.c"
        path.write_text(path.read_text().replace("pdata->pmsg_size = 0x100000;",
                                                "pdata->pmsg_size = 0x80000;"))
        with self.assertRaises(ValueError):
            p.verify_source(self.root)

    def test_tampered_unrelated_source_cannot_pass_verification(self):
        p.apply(self.root)
        path = self.root / "fs/pstore/ram.c"
        path.write_bytes(path.read_bytes() + b"/* unreviewed unrelated change */\n")
        with self.assertRaises(ValueError):
            p.verify_source(self.root)

    def test_duplicate_config_request_rejected_before_source_mutation(self):
        path = self.root / p.DEFCONFIG
        path.write_text(path.read_text() + (p.SYMBOL + "=y\n") * 2)
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            p.apply(self.root)
        self.assertEqual(self.contents(), before)

    def test_verifier_rejects_disabled_defconfig(self):
        p.apply(self.root)
        path = self.root / p.DEFCONFIG
        path.write_text(path.read_text().replace(p.SYMBOL + "=y", "# " + p.SYMBOL + " is not set"))
        with self.assertRaisesRegex(ValueError, "defconfig"):
            p.verify_source(self.root)


class ConfigGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / ".config"

    def write(self, values):
        self.path.write_text("".join(f"{key}={value}\n" for key, value in values.items()))

    def test_enabled_and_disabled_configs(self):
        self.write({**p.REQUIRED_CONFIG, p.SYMBOL: "y"})
        self.assertEqual(p.verify_config(self.path, "enabled")["status"], "VERIFIED")
        with self.assertRaises(ValueError):
            p.verify_config(self.path, "disabled")
        self.write(p.REQUIRED_CONFIG)
        self.assertEqual(p.verify_config(self.path, "disabled")["status"], "VERIFIED")
        with self.assertRaises(ValueError):
            p.verify_config(self.path, "enabled")

    def test_backend_must_be_builtin_and_console_preserved(self):
        for name in p.REQUIRED_CONFIG:
            with self.subTest(name=name):
                values = {**p.REQUIRED_CONFIG, p.SYMBOL: "y", name: "m"}
                self.write(values)
                with self.assertRaises(ValueError):
                    p.verify_config(self.path, "enabled")

    def test_resolved_duplicate_setting_rejected(self):
        self.write({**p.REQUIRED_CONFIG, p.SYMBOL: "y"})
        self.path.write_text(self.path.read_text() + "# " + p.SYMBOL + " is not set\n")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            p.verify_config(self.path, "enabled")


C_PRELUDE = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>

#define IS_ENABLED(x) (x)
struct device { int unused; };
struct persistent_ram_ecc_info {
    int block_size, ecc_size, symsize, poly;
    uint16_t *par;
};
struct ramoops_platform_data {
    unsigned long mem_size;
    uint64_t mem_address;
    unsigned int mem_type;
    unsigned long record_size, console_size, ftrace_size, pmsg_size;
    int max_reason;
    uint32_t flags;
    struct persistent_ram_ecc_info ecc_info;
};
static unsigned int warnings, infos;
static void mock_log(struct device *dev, const char *fmt, ...)
    __attribute__((format(printf, 2, 3)));
static void mock_log(struct device *dev, const char *fmt, ...)
{
    (void)dev;
    (void)fmt;
}
#define dev_warn(d, ...) (warnings++, mock_log(d, __VA_ARGS__))
#define dev_info(d, ...) (infos++, mock_log(d, __VA_ARGS__))
'''

C_TEST = r'''
static struct ramoops_platform_data original(void)
{
    const struct ramoops_platform_data p = {
        .mem_size = 0x240000,
        .mem_address = UINT64_C(0x880000000),
        .record_size = 0,
        .console_size = 0x40000,
        .pmsg_size = 0x200000,
        .max_reason = 1,
        .flags = 0xa5,
    };
    return p;
}

int main(void)
{
    struct device dev = {0};
    struct ramoops_platform_data p, before, expected;
    unsigned int i, info_before, warn_before;

    /* Preserve addresses, all supported mappings, ECC and dump policies. */
    for (i = 0; i < 24; i++) {
        p = original();
        p.mem_address += (uint64_t)i * UINT64_C(0x100000000);
        p.mem_type = i % 3;
        p.ecc_info.ecc_size = (i / 3) % 2 ? 16 : 0;
        p.ecc_info.block_size = 128;
        p.ecc_info.symsize = 8;
        p.ecc_info.poly = 0x11d;
        p.max_reason = (int)(i / 6);
        before = p;
        expected = p;
        info_before = infos;
        warn_before = warnings;
        if (CONFIG_PSTORE_RAM_POWERDIAG) {
            expected.record_size = 0x100000;
            expected.pmsg_size = 0x100000;
        }
        ramoops_powerdiag_layout(&dev, &p);
        assert(memcmp(&p, &expected, sizeof(p)) == 0);
        assert(warnings == warn_before);
        assert(infos == info_before + CONFIG_PSTORE_RAM_POWERDIAG);
        if (CONFIG_PSTORE_RAM_POWERDIAG) {
            unsigned long dumps = p.mem_size - p.console_size - p.pmsg_size - p.ftrace_size;
            assert(dumps / p.record_size == 1);
            assert(dumps % p.record_size == 0);
            assert(p.mem_address == before.mem_address);
            assert(dumps + p.console_size + p.pmsg_size == before.mem_size);
        }
    }

    /* Reject every incompatible field without changing ANY platform data. */
    for (i = 0; i < 10; i++) {
        p = original();
        switch (i) {
        case 0: p.mem_size = 0; break;
        case 1: p.mem_size = 0x200000; break;
        case 2: p.mem_size = 0x400000; break;
        case 3: p.record_size = 0x40000; break;
        case 4: p.console_size = 0x20000; break;
        case 5: p.pmsg_size = 0x100000; break;
        case 6: p.ftrace_size = 0x40000; break;
        case 7: p.record_size = 0x100000; break;
        case 8: p.console_size = 0; break;
        case 9: p.pmsg_size = 0; break;
        }
        before = p;
        warn_before = warnings;
        info_before = infos;
        ramoops_powerdiag_layout(&dev, &p);
        assert(memcmp(&p, &before, sizeof(p)) == 0);
        assert(infos == info_before);
        assert(warnings == warn_before + CONFIG_PSTORE_RAM_POWERDIAG);
    }
    return 0;
}
'''


class RuntimeGuardC(unittest.TestCase):
    def test_actual_helper_compiles_and_preserves_every_unrelated_field(self):
        compiler = shutil.which(os.environ.get("CC", "cc"))
        self.assertIsNotNone(compiler, "Host C compiler is required for runtime guard checks")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "runtime-guard.c"
            source.write_text(C_PRELUDE + p.C_HELPER + C_TEST)
            for enabled in (0, 1):
                with self.subTest(enabled=enabled):
                    binary = root / f"guard-{enabled}"
                    subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                                    "-Wformat=2", "-O2", f"-D{p.SYMBOL}={enabled}",
                                    str(source), "-o", str(binary)], check=True)
                    subprocess.run([str(binary)], check=True)


@unittest.skipUnless(os.environ.get("POWERDIAG_KERNEL_SOURCE"), "No actual kernel source fixture supplied")
class PinnedSourceIntegration(unittest.TestCase):
    def test_actual_pinned_upstream_is_patchable_and_verifiable(self):
        original_root = Path(os.environ["POWERDIAG_KERNEL_SOURCE"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (*p.SOURCE_BLOBS, p.DEFCONFIG):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(original_root / name, path)
            before = {name: (root / name).read_bytes() for name in p.SOURCE_BLOBS}
            for name, blob in p.SOURCE_BLOBS.items():
                self.assertEqual(p.git_blob(before[name]), blob)
            self.assertEqual(p.apply(root, check_only=True)["status"], "CHECKED_PATCHABLE")
            self.assertEqual(p.apply(root)["status"], "APPLIED")
            verified = p.verify_source(root)
            self.assertEqual(verified["status"], "VERIFIED")
            for name in p.SOURCE_BLOBS:
                self.assertEqual(p.transform(name, (root / name).read_bytes(), reverse=True), before[name])


if __name__ == "__main__":
    unittest.main()
