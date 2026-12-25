"""R4.3 offline comparison with pinned Android 17 QPR2 tools, only in fresh scratch directories."""
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TOOLS = json.loads((HERE / "tools.json").read_bytes())
METADATA = ["--header_version", "4", "--os_version", "17.0.0", "--os_patch_level", "2026-12"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, size=None):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size <= 100663296
            and (size is None or size == info.st_size), "regular input and length " + path.name)
    data = path.read_bytes()
    require(len(data) == info.st_size, "short input")
    return data


def write(path, data):
    with path.open("xb") as f:
        f.write(data)


def prepare(work, source, avb=False):
    for group in (["mkbootimg", "avb"] if avb else ["mkbootimg"]):
        for name, info in TOOLS[group]["files"].items():
            data = read(source / name)
            require(sha(data) == info["sha256"], "tool identity " + name)
            path = work / name
            path.parent.mkdir(exist_ok=True)
            write(path, data)


def run(work, name, args):
    p = subprocess.run([sys.executable, "-B", "-E", "-s", str(work / name), *args],
                       cwd=work, capture_output=True, timeout=60, check=False)
    require(p.returncode == 0, name + " " + p.stderr.decode(errors="replace")[-500:])
    return p.stdout


def roundtrip(work, name, original_size):
    """No argument returned by unpack_bootimg can affect output paths or run a command."""
    params = run(work, "unpack_bootimg.py", ["--boot_img", name+".img", "--out", name,
                                              "--format=mkbootimg", "-0"])
    args = params.decode().split("\0")
    require(args == METADATA + ["--kernel", name+"/kernel", "--ramdisk", name+"/ramdisk",
                                "--cmdline", "", ""], "unpacked metadata")
    run(work, "mkbootimg.py", args[:-1] + ["--output", name+".repack"])
    h = hashlib.sha256()
    with (work / (name+".repack")).open("rb") as new, (work / (name+".img")).open("rb") as old:
        require((work / (name+".repack")).stat().st_size == original_size, "repack size")
        header = new.read(4096)
        new.seek(0)
        while chunk := new.read(512 * 1024):
            require(old.read(len(chunk)) == chunk, "different AOSP payload")
            h.update(chunk)
    return dict(bytes=original_size, sha256=h.hexdigest(), header_sha256=sha(header),
                kernel_bytes=(work / name / "kernel").stat().st_size,
                ramdisk_bytes=(work / name / "ramdisk").stat().st_size,
                metadata=METADATA, empty_cmdline=True, roundtrip=True)


def compare(tools, image, model):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare(work, tools)
        write(work / "Image", image)
        args = ["--kernel", "Image"]
        run(work, "mkbootimg.py", args + METADATA[:2] + ["--output", "default.img"])
        other = read(work / "default.img", len(model))
        delta = [i for i in range(4096) if other[i] != model[i]]
        require(delta == [16, 17, 19] and other[16:20] == bytes(4)
                and other[4096:] == model[4096:], "default argument control")
        run(work, "mkbootimg.py", args + METADATA + ["--output", "explicit.img"])
        exact = read(work / "explicit.img", len(model))
        require(model == exact, "mkbootimg vs header reconstruction")
        write(work / "candidate.img", exact)
        report = roundtrip(work, "candidate", len(exact))
        require(read(work / "candidate/kernel") == image and report["ramdisk_bytes"] == 0,
                "extracted kernel or ramdisk")
        return dict(explicit=report, default_sha256=sha(other), default_header_delta=delta,
                    default_os_field=0, matched_extracted_image=True)
