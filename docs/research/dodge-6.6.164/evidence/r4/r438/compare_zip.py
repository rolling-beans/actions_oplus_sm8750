#!/usr/bin/env python3
"""Compare the two pinned module archives without extracting or running files."""
from pathlib import Path
import hashlib
import io
import json
import re
import sys
import zipfile

if not __debug__:
    raise RuntimeError("Run without -O")


def unpack(path, pin):
    assert path.is_file() and path.stat().st_size == pin["bytes"]
    blob = path.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == pin["sha256"]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert z.testzip() is None
        attrs = {entry.filename: entry.external_attr for entry in z.infolist()}
        assert len(attrs) == len(z.namelist()) == 51
        members = {n: z.read(n) for n in attrs if not n.endswith("/")}
        assert len(members) == 44
        return members, attrs


def compare(previous, current):
    folder = Path(__file__).resolve().parent
    old = json.loads((folder.parent / "r436" / "result.json").read_text())["archive"]
    ref = json.loads((folder / "result.json").read_text())["archive"]
    a, ma = unpack(previous, old)
    b, mb = unpack(current, ref)
    assert a.keys() == b.keys() and ma.keys() == mb.keys()
    diff = sorted(n for n in a if a[n] != b[n])
    assert diff == ["customize.sh", "uninstall.sh"]
    hashes = {n: hashlib.sha256(data).hexdigest() for n, data in b.items() if n.startswith("bin/")}
    assert hashes == old["bin_sha256"] == ref["bin_sha256"]
    for n in ("bin/kpatch", "bin/kpimg"):
        assert set(re.findall(rb"hello[0-9]+", b[n])) == {b"hello1158"}
    return dict(content_changed=diff, equal_files=len(a)-len(diff),
                differing_external_attrs=sum(ma[n] != mb[n] for n in ma),
                equal_binaries=len(hashes))


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), sort_keys=True))
