"""Read the exact R4.36 archive without extracting it or running its contents."""
from pathlib import Path
import hashlib
import io
import json
import re
import stat
import sys
import zipfile


def require(value, message):
    if not value:
        raise ValueError(message)


def inspect(path):
    ref = json.loads(Path(__file__).with_name("result.json").read_text(encoding="utf-8"))["archive"]
    require(path.is_file() and path.stat().st_size == ref["bytes"], "unexpected input size or type")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == ref["sha256"], "archive digest mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(archive.testzip() is None, "corrupt member")
        names = archive.namelist()
        require(len(names) == len(set(names)) == ref["entries"], "bad entry count")
        files = {}
        for entry in archive.infolist():
            name = entry.filename
            require(not stat.S_ISLNK(entry.external_attr >> 16), "symlink")
            require(not name.startswith("/") and "\\" not in name and ".." not in name.split("/"), "path")
            if not entry.is_dir():
                require(not name.lower().endswith((".kpm", ".ko", ".o", ".apk", ".img")), "extra file")
                files[name] = archive.read(entry)
    require(len(files) == ref["files"], "bad file count")
    binaries = {n: hashlib.sha256(b).hexdigest() for n, b in files.items() if n.startswith("bin/")}
    require(binaries == ref["bin_sha256"], "unexpected binary")
    for n in ("bin/kpimg", "bin/kpatch"):
        require(set(re.findall(rb"hello[0-9]+", files[n])) == {b"hello1158"}, "marker mismatch")
    props = files["module.prop"].splitlines()
    for line in (b"id=PatchNest", b"version=0.4.1-rc2", b"versionCode=26"):
        require(props.count(line) == 1, "wrong metadata")
    hits = {n: b.count(b"remove_system_su") for n, b in files.items() if b"remove_system_su" in b}
    require(hits == {"patch/util_functions.sh": 1}, "unexpected cleanup reference")
    require(b"remove_system_su() {" in files["patch/util_functions.sh"], "cleanup definition")
    group = [n for n in files if n.startswith(("webroot/", "bin/", "patch/"))]
    require(len(group) == 30 and "detect_env.sh" in files, "unexpected file set")
    return {"sha256": ref["sha256"], "files": len(files), "marker": "hello1158", "group_files": len(group)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B verify_zip.py ARCHIVE")
    try:
        print(json.dumps(inspect(Path(sys.argv[1])), sort_keys=True))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise SystemExit(str(exc))
