"""Build and verify the private B-only AK3 candidate. No device interface."""
from pathlib import Path
import argparse
import io
import json
import re
import stat
import zipfile
import zlib

import boot48 as b
from boot48 import sha, require, E

HERE = Path(__file__).resolve().parent
ENTRY = "META-INF/com/google/android/update-binary"
STUB = "META-INF/com/google/android/updater-script"
CORE = "tools/ak3-core.sh"
REVIEW = E / "r48/envelope.json"
HISTORY = E / "r47/anykernel.json"
RECIPE = "03c58ef0f454f864abaed616e3d05b39c442d386193590490c5fc6f404ebb749"


def template(path):
    previous = json.loads(HISTORY.read_text())
    raw = path.read_bytes()
    require(sha(raw) == previous["archives"]["343"]["actions_sha256"], "expected #343")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        outer, = z.namelist()
        source = z.read(outer)
    require(sha(source) == previous["archives"]["343"]["inner_sha256"], "unexpected template")
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        items = {name: z.read(name) for name in ("LICENSE", CORE, STUB)}
    for k, data in items.items():
        require(sha(data) == previous["common_sha256"][k], "template changed")
    # Keep the original AK3 setup variables and generic helpers. Replace auto-detection
    # and repacking with the narrow full-image path. No code from the ZIP runs here.
    base = items[CORE].split(b"### file/directory attributes functions:", 1)[0]
    require(b"file_getprop()" in base and b"setup_ak;" not in base, "AK3 boundary")
    items[CORE] = base + (HERE / "core48.sh").read_bytes()
    return items


def expand(name, **bindings):
    text = (HERE / name).read_text()
    for field, value in bindings.items():
        token = "@" + field + "@"
        require(text.count(token) == 1 and re.fullmatch("[0-9a-f]{64}", value), "binding " + field)
        text = text.replace(token, value)
    require(not re.search("@[A-Z]+@", text), "unexpected variable")
    return text.encode()


def contents(boot, init, template_path, lkm, receipt):
    require(sha(boot) == receipt["boot_sha256"] == RECIPE and sha(init) == b.STOCK_INIT, "target images")
    require(re.fullmatch("[a-f0-9]{64}", lkm) and lkm not in (b.STOCK_INIT, b.STOCK_BOOT, RECIPE),
            "private baseline")
    require(receipt["status"] == "REVIEW_REQUIRED" and all(receipt[k] is False for k in
            ("chain_key_matches", "release_allowed", "boot_allowed", "boot_tested")), "scope")
    files = template(template_path)
    files["boot.img"] = boot
    files["init_boot.img"] = init
    files["boot-public.pem"] = receipt["public_pem"].encode()
    files["NOTICE.ru.txt"] = (HERE / "NOTICE.ru.txt").read_bytes()
    files["anykernel.sh"] = expand("anykernel.sh.in", BOOT=RECIPE, STOCK=b.STOCK_BOOT,
                                   CLEAN=b.STOCK_INIT, LKM=lkm)
    files[ENTRY] = expand("update-binary.in", CORE=sha(files[CORE]), SCRIPT=sha(files["anykernel.sh"]),
                          BOOT=RECIPE, CLEAN=b.STOCK_INIT)
    return files


def pack(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", allowZip64=False) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 25, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if name in (ENTRY, CORE, "anykernel.sh") else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return stream.getvalue()


def verify(raw, files):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist() == sorted(files) and z.namelist().count(ENTRY) == 1 and
                z.comment == b"", "members or duplicate names")
        for info in z.infolist():
            name = info.filename
            require(stat.S_ISREG(info.external_attr >> 16) and info.file_size == len(files[name])
                    and info.compress_type == zipfile.ZIP_DEFLATED and not info.flag_bits,
                    "member metadata")
            require(z.read(info) == files[name], "member " + name)
    require(raw == pack(files), "noncanonical ZIP")
    return dict(name="Dodge-6.6.164-354-R4.8-AnyKernel3-B-TEST.zip", bytes=len(raw),
                sha256=sha(raw), zlib=zlib.ZLIB_RUNTIME_VERSION, members=sorted(files),
                boot_sha256=RECIPE, init_boot_sha256=b.STOCK_INIT, template="343",
                profile="BakaSU 35351, explicit B, known LKM or already pristine OTA init_boot",
                default_exit=20, target_tested=False, flash_allowed=False, boot_allowed=False,
                release_allowed=False, status="REVIEW_REQUIRED")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    b.inputs(cli)
    cli.add_argument("template", type=Path)
    cli.add_argument("private_init_sha256", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    a = cli.parse_args()
    evidence = json.loads(REVIEW.read_text())
    inputs = b.load(a)
    image = b.reconstruct(*inputs, evidence)
    items = contents(image, inputs[-1], a.template, a.private_init_sha256.read_text().strip(), evidence)
    if a.out:
        raw = pack(items)
        report = verify(raw, items)
        require(a.out.name == report["name"], "candidate filename")
        with a.out.open("xb") as file:
            file.write(raw)
    else:
        report = verify(a.verify.read_bytes(), items)
    print(json.dumps(report, indent=2))
