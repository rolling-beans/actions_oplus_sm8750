"""Offline tests. All positive Windows bootloader fixtures are simulated."""
import copy
import json
from pathlib import Path
import re
import unittest

import layout
import loopback
import preflight as pre

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / (name + ".json")).read_text())


def synthetic():
    return dict(host="Windows", client="35.0.2-12147458", device_count=1, client_sha256=pre.FASTBOOT,
                api_sha256=pre.API, usb_sha256=pre.USB,
                host_images={k: dict(bytes=n, sha256=h) for k, (n, h) in pre.STOCK.items()},
                getvar={**pre.EXPECT, **{k: hex(v) for k, v in pre.SIZES.items()},
                        "slot-retry-count:b": "0", "max-download-size": "0x10000000"})


class Reports(unittest.TestCase):
    def setUp(self):
        self.ok = synthetic()

    def refuse(self, obj, field):
        result = pre.review(obj, copy.deepcopy(obj))
        self.assertIn(field, result["errors"])
        self.assertEqual(result["preflight"], "STOP")

    def test_simulation_never_authorizes(self):
        result = pre.review(self.ok, copy.deepcopy(self.ok))
        self.assertEqual(result["preflight"], "CONSISTENT_READINGS_ONLY")
        for key in ("boot_allowed", "flash_allowed", "release_allowed", "device_identity_verified",
                    "freshness_verified", "readback_verified"):
            self.assertIs(result[key], False)

    def test_real_pre_merge_trace_cannot_pass(self):
        before = read("../r45/usb")
        self.refuse(before, "snapshot-update-status")
        self.refuse(before, "slot-successful:b")
        self.refuse(before, "client_sha256")
        self.refuse(before, "has-slot:boot")

    def test_post_merge_is_not_a_new_bootloader_trace(self):
        after = read("../r46/stock")
        bc = after["boot_control"]
        self.assertEqual([bc["current"], bc["active_next"], bc["merge"]], [1, 1, 0])
        self.assertEqual([(i["bootable"], i["successful"]) for i in bc["slots"]],
                         [(False, True), (True, True)])
        self.refuse(after, "getvar")

    def test_missing_answers(self):
        for k in pre.QUERIES:
            with self.subTest(k=k):
                report = synthetic()
                del report["getvar"][k]
                self.refuse(report, k)

    def test_unexpected_and_unsafe_replies(self):
        for k, value in {"is-userspace": "yes", "current-slot": "a", "product": "dodge",
                         "slot-count": "1", "unlocked": "no", "snapshot-update-status": "merging",
                         "slot-successful:b": "no", "slot-unbootable:b": "yes",
                         "slot-retry-count:b": "-1", "has-slot:boot": "no",
                         "has-slot:boot_b": "yes", "has-slot:init_boot_b": "yes",
                         "has-slot:init_boot": "no", "is-logical:boot_b": "yes",
                         "is-logical:init_boot_b": "", "partition-size:boot_b": "0x800000",
                         "partition-size:init_boot_b": "0x6000000"}.items():
            with self.subTest(k=k):
                report = synthetic()
                report["getvar"][k] = value
                self.refuse(report, k)

    def test_download_limit_and_numbers(self):
        field = "max-download-size"
        for value in (None, "0", "0x5ffffff", "0x100000000", True, "100663296 bytes", "96MiB", "06000000"):
            self.ok["getvar"][field] = value
            self.refuse(self.ok, field)
        self.ok["getvar"][field] = "100663296"
        self.assertEqual(pre.one(self.ok), [])

    def test_wrong_client_and_target_count(self):
        for key, value in (("host", "Linux"), ("client", "37"), ("client_sha256", "0" * 64),
                           ("api_sha256", pre.USB), ("usb_sha256", pre.API),
                           ("device_count", 0), ("device_count", 2), ("device_count", True)):
            self.refuse({**self.ok, key: value}, key)

    def test_wrong_ota_or_lkm(self):
        for name in pre.STOCK:
            for field, value in (("bytes", 4096), ("sha256", "f" * 64)):
                report = synthetic()
                report["host_images"][name][field] = value
                self.refuse(report, name + ".img")
            self.refuse({**self.ok, "host_images": {}}, name + ".img")

    def test_two_valid_but_different_readings(self):
        other = synthetic()
        other["getvar"]["slot-retry-count:b"] = "7"
        self.assertEqual(pre.review(self.ok, other)["errors"], ["readings differ"])

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"current-slot":"a","current-slot":"b"}', object_pairs_hook=pre.unique)

    def test_collector_contract_static_only(self):
        src = (HERE / "Read-Stock37.ps1").read_text(encoding="ascii")
        names = src.split("$Queries = @(", 1)[1].split(")", 1)[0]
        self.assertEqual(re.findall("'([^']+)'", names), pre.QUERIES)
        for h in [pre.FASTBOOT, pre.API, pre.USB, *(v[1] for v in pre.STOCK.values())]:
            self.assertEqual(src.count(h), 1)
        self.assertNotRegex(src.lower(), r"\b(flash|erase|reboot|set.active|format|bootloader-unlock)\b")
        self.assertIn('"-s $Target getvar $Query"', src)
        self.assertLess(src.index("if (!$Probe)"), src.index("$Report['getvar'] = Read-DodgeVariables"))


class Receipts(unittest.TestCase):
    def test_scope_and_sources(self):
        src, run = read("sources"), read("../r43/candidate")
        for key in ("run", "attempt", "status"):
            self.assertEqual(src[key], run[key])
        self.assertEqual(src["head_sha"], run["head"])
        for key in ("boot_allowed", "boot_tested", "flash_allowed", "release_allowed",
                    "phone_accessed", "windows_accessed", "production_signing"):
            self.assertIs(src[key], False)
        fb = src["fastboot"]
        wire = (HERE / "loopback.json").read_bytes()
        self.assertEqual(fb["wire_receipt_sha256"], layout.sha(wire))
        self.assertEqual(fb["client"], read("../r45/usb")["client"])
        self.assertEqual(fb["trials_per_run"], len(read("loopback")["trials"]))
        self.assertEqual(read("layout")["avbtool_sha256"],
                         read("../r43/tools")["avb"]["files"]["avbtool.py"]["sha256"])

    def test_unchanged_gates(self):
        d = read("../r42a/linked-report")
        self.assertEqual(len(d["checks"]), 56)
        self.assertEqual({k for k, b in d["checks"].items() if b is False},
                         {"unique_zsmalloc", "exact_rc2_build_config", "exact_rc2_linked_exports",
                          "module_policy_and_dependencies", "all_13_2_and_early"})
        self.assertEqual(d["image_sha256"], layout.IMAGE)
        for d in (read("layout"), read("../r42a/review"), read("../r43/candidate")):
            self.assertEqual(d["status"], "REVIEW_REQUIRED")
            self.assertTrue(all(d[k] is False for k in ("release_allowed", "boot_allowed", "boot_tested")))

    def test_lab_key_failure_matters(self):
        r, stock = read("layout"), read("../r43/stock")["binding"]
        self.assertEqual(r["stock_boot_chain_key_sha256"], stock["boot_key_sha256"])
        self.assertEqual(r["stock_chain_location"], stock["boot_chain_location"])
        self.assertEqual(r["stock_top_sha256"], stock["vbmeta_sha256"])
        for path in ("../r41/device/state", "../r44/state"):
            self.assertEqual(r["padded_top_sha256"], read(path)["stored_b"]["physical"]["vbmeta"]["sha256"])
        self.assertEqual(r["stock_top_flags"], stock["original_flags"])
        self.assertTrue(all(r[k] is True for k in ("ephemeral_lab_key_verified", "lab_mutation_rejected",
                                                   "stock_chain_rejected_lab_key", "stock_metadata_signatures")))
        self.assertIsNone(r["device_decision"])
        self.assertIs(r["flashable"], False)
        self.assertIs(r["image_exported"], False)

    def test_geometry(self):
        d, q = read("layout"), read("../r43/candidate")["pre_avb"]
        self.assertEqual(d["input_sha256"], q["sha256"])
        self.assertEqual(d["kernel_sha256"], q["kernel_sha256"])
        self.assertEqual(d["covered_bytes"], q["bytes"])
        self.assertEqual(d["margin"], q["layout"]["remaining_bytes"])
        self.assertEqual(d["vbmeta_offset"], d["covered_bytes"])
        self.assertEqual(d["footer_offset"], d["vbmeta_offset"] + d["vbmeta_bytes"] +
                         d["zero_padding_after_vbmeta"])
        self.assertEqual(d["footer_offset"] + d["footer_bytes"], pre.STOCK["boot"][0])
        self.assertEqual(d["max_avb_payload"], d["covered_bytes"] + d["margin"])

    def test_images(self):
        d = read("../r45/usb")["host_images"]
        self.assertEqual({k: (v["bytes"], v["sha256"]) for k, v in d.items()}, pre.STOCK)
        self.assertEqual({k + "_b": v for k, v in pre.STOCK.items()}, loopback.STOCK)
        self.assertEqual(d["init_boot"]["sha256"], read("../r43/candidate")["required_clean_init_boot_sha256"])

    def test_wire(self):
        data = read("loopback")
        self.assertEqual(data["linux_fastboot_sha256"], loopback.BIN)
        self.assertFalse(data["usb"] or data["windows_executed"] or data["flash_performed"])
        cases = {"direct", "slot", "deny-download", "deny-flash", "double", "unknown-base"}
        self.assertEqual(len(data["trials"]), 2 * len(cases))
        self.assertEqual({(d["part"], d["case"]) for d in data["trials"]},
                         {(p, c) for p in loopback.STOCK for c in cases})
        for d in data["trials"]:
            p, c, cmds = d["part"], d["case"], d["commands"]
            size, h = loopback.STOCK[p]
            self.assertIn("getvar:has-slot:" + (p[:-2] if c in ("slot", "unknown-base") else p), cmds)
            self.assertNotIn("getvar:snapshot-update-status", cmds)
            self.assertEqual((d["bytes"], d["sha256"]), (0, None) if c == "deny-download" else (size, h))
            rest = ["download:%08x" % size]
            if c != "deny-download":
                rest.append("flash:" + {"double": p + "_b", "unknown-base": p[:-2]}.get(c, p))
            self.assertEqual([s for s in cmds if not s.startswith("getvar:")], rest)
            self.assertEqual(d["exit_code"] == 0, c in ("slot", "direct"))

    def test_template(self):
        r, older = read("anykernel"), read("../r42a/historical")
        src, = [d for d in read("../r42/packaging")["repos"] if d["repo"] == "palazik/AnyKernel3"]
        self.assertEqual(r["template_commit"], src["commit"])
        self.assertEqual(r["source_blobs"], src["blobs"])
        self.assertEqual(r["identical_non_image_files"], 12)
        self.assertTrue(all(r[k] is False for k in ("installer_executed", "zip_generated", "paired_clean_init_boot")))
        for number in ("343", "348"):
            self.assertEqual(older[number]["archive_sha256"], r["archives"][number]["actions_sha256"])
            self.assertEqual(older[number]["image_sha256"], r["archives"][number]["image_sha256"])


if __name__ == "__main__":
    unittest.main()
