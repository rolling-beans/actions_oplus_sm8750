"""Compare two historical installers as bytes. Never extract or execute them."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

BASE = Path(__file__).resolve().parent.parent


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(paths):
    old = json.loads((BASE / "r42a/historical.json").read_text())
    source, = [r for r in json.loads((BASE / "r42/packaging.json").read_text())["repos"]
               if r["repo"] == "palazik/AnyKernel3"]
    results, binaries = {}, []
    for num, path in zip(("343", "348"), paths, strict=True):
        raw = path.read_bytes()
        require(sha(raw) == old[num]["archive_sha256"], "unexpected Actions archive")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            name, = z.namelist()
            inner = z.read(name)
        with zipfile.ZipFile(io.BytesIO(inner)) as ak:
            require(len(ak.infolist()) == len(set(ak.namelist())) == 18, "entries")
            files = {f.filename: ak.read(f) for f in ak.infolist() if not f.is_dir()}
        image = files.pop("Image")
        for path, blob in source["blobs"].items():
            data = files[path]
            git = hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False)
            require(git.hexdigest() == blob, "unexpected blob")
        require({"LICENSE", "anykernel.sh"} == {f for f in files if "/" not in f}, "root files")
        require(not any(f.startswith(("tools/avb/", "ramdisk/", "vendor_ramdisk/", "vendor_patch/"))
                        for f in files), "unexpected payload")
        binaries.append(files)
        results[num] = dict(actions_sha256=sha(raw), inner_sha256=sha(inner), image_sha256=sha(image))
    require(binaries[0] == binaries[1], "different supporting files")
    files = binaries[0]
    entry = files["META-INF/com/google/android/update-binary"].decode()
    setup = files["anykernel.sh"].decode()
    core = files["tools/ak3-core.sh"].decode()
    require("$4" not in entry and "${4}" not in entry and "SLOT_SELECT" not in entry, "slot arg")
    require(all(i in setup.splitlines() for i in ("do.devicecheck=0", "BLOCK=boot",
            "IS_SLOT_DEVICE=auto", "PATCH_VBMETA_FLAG=auto")), "defaults")
    require("init_boot" not in setup and "SLOT_SELECT" not in setup, "target")
    require(all(t in core for t in ('[ -d /postinstall/tmp -a ! "$SLOT_SELECT" ]',
            "SLOT_SELECT=inactive;", "_b) SLOT=_a;;", "for part in $name$SLOT $name;",
            "cat boot-new.img /dev/zero > $BLOCK 2>/dev/null || true;",
            "magiskboot repack $nocompflag $BOOTIMG")), "unreviewed installer")
    return dict(archives=results, template_commit=source["commit"], source_blobs=source["blobs"],
                identical_non_image_files=len(files), common_sha256={k: sha(files[k]) for k in sorted(files)},
                installer_executed=False, zip_generated=False, paired_clean_init_boot=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path, nargs=2)
    print(json.dumps(inspect(cli.parse_args().archives), indent=2))
