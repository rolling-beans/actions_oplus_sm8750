#!/usr/bin/env python3
"""Opt-in OnePlus 13 ramoops source adapter; never touches a running device.

  powerdiag_kernel.py apply KERNEL_ROOT [--check] [--report JSON]
  powerdiag_kernel.py verify-source KERNEL_ROOT [--report JSON]
  powerdiag_kernel.py verify-config CONFIG --expect enabled|disabled [--report JSON]

Only the two pinned pstore source files below are accepted. A changed upstream
implementation needs a new review. The runtime guard preserves an unfamiliar
layout instead of making ramoops unavailable. Physical allocation, panic policy,
memory mapping, ECC and dump-reason policy remain the platform's responsibility.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re

PROFILE = "op13-pstore-v1"
KERNEL_REVISION = "7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b"
SYMBOL = "CONFIG_PSTORE_RAM_POWERDIAG"
DEFCONFIG = "arch/arm64/configs/gki_defconfig"
SOURCE_BLOBS = {
    "fs/pstore/ram.c": "88b34fdbf7592fd5e7a469cf9d84229b48557b1b",
    "fs/pstore/Kconfig": "3acc38600cd1a2d026dfe82132696ad3d1f650dc",
}
REQUIRED_CONFIG = {
    "CONFIG_PRINTK": "y",
    "CONFIG_PSTORE": "y",
    "CONFIG_PSTORE_RAM": "y",
    "CONFIG_PSTORE_CONSOLE": "y",
    "CONFIG_PSTORE_PMSG": "y",
}
LAYOUT = {
    "reserved_bytes": 0x240000,
    "record_bytes": 0x100000,
    "console_bytes": 0x40000,
    "pmsg_bytes": 0x100000,
    "ftrace_bytes": 0,
    "dmesg_records": 1,
    "physical_address": "existing platform allocation; unchanged",
    "max_reason": "existing platform policy; unchanged",
    "mem_type": "existing platform mapping; unchanged, reported in runtime printk",
    "ecc_size": "existing platform ECC; unchanged, reported in runtime printk",
}
RUNTIME_GUARD = {
    "reserved_bytes": 0x240000,
    "record_bytes": 0,
    "console_bytes": 0x40000,
    "pmsg_bytes": 0x200000,
    "ftrace_bytes": 0,
}

# Keep the actual helper available to the host C test. This exact text is also
# inserted into ram.c, so the test exercises the code shipped to the kernel.
C_HELPER = r'''/*
 * POWERDIAG_OP13_V1: repartition only the observed OnePlus 13 layout.
 * The platform supplies the reserved range; never invent or extend it.
 * Keeping this after DT parsing is essential: module size parameters are not
 * overrides for the platform data populated from DT.
 */
static void ramoops_powerdiag_layout(struct device *dev,
				     struct ramoops_platform_data *pdata)
{
	if (!IS_ENABLED(CONFIG_PSTORE_RAM_POWERDIAG))
		return;

	if (pdata->mem_size != 0x240000 || pdata->record_size ||
	    pdata->console_size != 0x40000 || pdata->pmsg_size != 0x200000 ||
	    pdata->ftrace_size) {
		dev_warn(dev, "powerdiag-v1: layout unchanged: mem=%#lx record=%#lx "
			 "console=%#lx pmsg=%#lx ftrace=%#lx type=%u ecc=%d\n",
			 pdata->mem_size, pdata->record_size, pdata->console_size,
			 pdata->pmsg_size, pdata->ftrace_size, pdata->mem_type,
			 pdata->ecc_info.ecc_size);
		return;
	}

	/* 1 MiB panic record + 256 KiB console + 1 MiB pmsg. */
	pdata->record_size = 0x100000;
	pdata->pmsg_size = 0x100000;
	dev_info(dev, "powerdiag-v1: 1MiB panic, 256KiB console, 1MiB pmsg; "
		 "mem=%#lx@%#llx type=%u ecc=%d max_reason=%d unchanged\n",
		 pdata->mem_size, (unsigned long long)pdata->mem_address,
		 pdata->mem_type, pdata->ecc_info.ecc_size, pdata->max_reason);
}

'''
PROBE_ANCHOR = "static int ramoops_probe(struct platform_device *pdev)\n"
CALL_ANCHOR = "\tif (!pdata->mem_size || (!pdata->record_size && !pdata->console_size &&\n"
CALL = "\tramoops_powerdiag_layout(dev, pdata);\n\n"
KCONFIG_ANCHOR = "config PSTORE_ZONE\n"
KCONFIG_BLOCK = '''config PSTORE_RAM_POWERDIAG
	bool "OnePlus 13 diagnostic ramoops layout"
	depends on PSTORE_RAM = y
	default n
	help
	  On the observed OnePlus 13 0x240000-byte reserved area, replace
	  the 2 MiB pmsg allocation with 1 MiB pmsg and one 1 MiB panic
	  record. Keep the 256 KiB console allocation and existing dump
	  reason policy. Unfamiliar layouts are left unchanged.

	  The physical address and total reserved size are never changed.
	  This requires RAM retention across reset; it cannot survive loss
	  of power or firmware clearing the region. Changing layouts also
	  changes log offsets, so archive existing pstore files beforehand.
	  This is an opt-in diagnostic profile. If unsure, say N.

'''


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def transform(relative, data, reverse=False):
    text = data.decode("utf-8")
    if relative == "fs/pstore/ram.c":
        replacements = [(PROBE_ANCHOR, C_HELPER + PROBE_ANCHOR),
                        (CALL_ANCHOR, CALL + CALL_ANCHOR)]
    elif relative == "fs/pstore/Kconfig":
        replacements = [(KCONFIG_ANCHOR, KCONFIG_BLOCK + KCONFIG_ANCHOR)]
    else:
        raise ValueError(f"Unrecognized source path: {relative}")
    for old, new in replacements:
        if reverse:
            old, new = new, old
        text = replace_once(text, old, new, relative)
    return text.encode("utf-8")


def inspect_sources(root):
    """Accept only exact pinned originals or their exact adapter output."""
    states, originals, prepared = {}, {}, {}
    for relative, expected_blob in SOURCE_BLOBS.items():
        data = (root / relative).read_bytes()
        if git_blob(data) == expected_blob:
            original = data
            state = "original"
        else:
            try:
                original = transform(relative, data, reverse=True)
            except (UnicodeError, ValueError) as exc:
                raise ValueError(f"{relative}: unreviewed source; refusing patch") from exc
            if git_blob(original) != expected_blob:
                raise ValueError(f"{relative}: source differs from pinned upstream")
            if transform(relative, original) != data:
                raise ValueError(f"{relative}: diagnostic patch differs from reviewed adapter")
            state = "patched"
        states[relative] = state
        originals[relative] = original
        prepared[relative] = transform(relative, original)
    if len(set(states.values())) != 1:
        raise ValueError("Partially patched source tree; restore/review before retrying")
    return next(iter(states.values())), originals, prepared


def symbol_lines(text):
    pattern = re.compile(r"^(?:" + SYMBOL + r"=.*|# " + SYMBOL + r" is not set)$")
    return [line for line in text.splitlines() if pattern.fullmatch(line)]


def enable_defconfig(data):
    text = data.decode("utf-8")
    rows = symbol_lines(text)
    if len(rows) > 1:
        raise ValueError(f"Duplicate {SYMBOL} requests in defconfig")
    if rows == [SYMBOL + "=y"]:
        return data
    if rows:
        text = replace_once(text, rows[0], SYMBOL + "=y", DEFCONFIG)
    else:
        if text and not text.endswith("\n"):
            raise ValueError("defconfig must have a trailing newline")
        text += SYMBOL + "=y\n"
    return text.encode("utf-8")


def source_report(status, originals, prepared):
    return {
        "schema": 1,
        "profile": PROFILE,
        "status": status,
        "kernel_revision": KERNEL_REVISION,
        "files": {
            name: {"before_sha256": sha256(originals[name]),
                   "after_sha256": sha256(prepared[name]),
                   "source_git_blob": SOURCE_BLOBS[name]}
            for name in SOURCE_BLOBS
        },
        "config": {SYMBOL: "y"},
        "layout": dict(LAYOUT),
        "runtime_guard": dict(RUNTIME_GUARD),
        "runtime_layout_verified": False,
    }


def apply(root, check_only=False):
    root = Path(root)
    state, originals, prepared = inspect_sources(root)
    config_path = root / DEFCONFIG
    before_config = config_path.read_bytes()
    after_config = enable_defconfig(before_config)
    # Validate everything before the first write. Unfamiliar sources must not
    # leave a half-applied patch or a new config request behind.
    if not check_only:
        for relative, data in prepared.items():
            path = root / relative
            if path.read_bytes() != data:
                path.write_bytes(data)
        if before_config != after_config:
            config_path.write_bytes(after_config)
    if state == "patched" and before_config == after_config:
        status = "ALREADY_APPLIED"
    else:
        status = "CHECKED_PATCHABLE" if check_only else "APPLIED"
    report = source_report(status, originals, prepared)
    report["defconfig"] = {"path": DEFCONFIG,
                           "before_sha256": sha256(before_config),
                           "after_sha256": sha256(after_config)}
    return report


def verify_source(root):
    """Verify actual patched sources and defconfig without modifying anything."""
    root = Path(root)
    state, originals, prepared = inspect_sources(root)
    if state != "patched":
        raise ValueError("Diagnostic source patch is absent")
    config = (root / DEFCONFIG).read_bytes()
    if symbol_lines(config.decode("utf-8")) != [SYMBOL + "=y"]:
        raise ValueError(f"defconfig must request exactly one {SYMBOL}=y")
    report = source_report("VERIFIED", originals, prepared)
    report["defconfig"] = {"path": DEFCONFIG, "sha256": sha256(config)}
    return report


def parse_config(data):
    values = {}
    for line in data.decode("utf-8").splitlines():
        setting = re.fullmatch(r"(CONFIG_[A-Za-z0-9_]+)=(.*)", line)
        disabled = re.fullmatch(r"# (CONFIG_[A-Za-z0-9_]+) is not set", line)
        if setting:
            key, value = setting.groups()
        elif disabled:
            key, value = disabled.group(1), "n"
        else:
            continue
        if key in values:
            raise ValueError(f"Duplicate setting in resolved config: {key}")
        values[key] = value
    return values


def verify_config(path, expect):
    data = Path(path).read_bytes()
    values = parse_config(data)
    if expect not in ("enabled", "disabled"):
        raise ValueError(f"Unknown diagnostic config expectation: {expect}")
    if expect == "enabled":
        required = {**REQUIRED_CONFIG, SYMBOL: "y"}
        bad = {name: values.get(name, "missing") for name, value in required.items()
               if values.get(name) != value}
        if bad:
            raise ValueError(f"Diagnostic config requirements not satisfied: {bad}")
    elif values.get(SYMBOL, "n") != "n":
        raise ValueError("Diagnostic layout enabled in a non-diagnostic build")
    return {"schema": 1, "profile": PROFILE, "status": "VERIFIED",
            "expected": expect, "config_sha256": sha256(data),
            "config": {name: values.get(name, "n")
                       for name in (*REQUIRED_CONFIG, SYMBOL)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("apply", "verify-source", "verify-config"):
        sub = commands.add_parser(command)
        sub.add_argument("path", type=Path)
        sub.add_argument("--report", type=Path)
        if command == "apply":
            sub.add_argument("--check", action="store_true")
        elif command == "verify-config":
            sub.add_argument("--expect", choices=("enabled", "disabled"), required=True)
    args = parser.parse_args()
    try:
        if args.command == "apply":
            report = apply(args.path, args.check)
        elif args.command == "verify-source":
            report = verify_source(args.path)
        else:
            report = verify_config(args.path, args.expect)
        encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(encoded, encoding="utf-8")
        print(encoded, end="")
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(1, f"powerdiag: {exc}\n")


if __name__ == "__main__":
    main()
