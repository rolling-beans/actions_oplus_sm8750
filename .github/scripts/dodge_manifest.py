"""Stream mode, SHA-256 and relative name, including symlinks, assembly and Kbuild."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat


def capture(root, target):
    count = 0
    digest = hashlib.sha256()
    with target.open("wb") as stream, gzip.GzipFile(
            filename="", fileobj=stream, mode="wb", compresslevel=3, mtime=0) as archive:
        def visit(directory):
            nonlocal count
            for path in sorted(directory.iterdir(), key=lambda p: os.fsencode(p.name)):
                if path.name == ".git":
                    continue
                mode = path.lstat().st_mode
                if stat.S_ISDIR(mode):
                    visit(path)
                    continue
                if stat.S_ISLNK(mode):
                    value = hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()
                    kind = "120000"
                elif stat.S_ISREG(mode):
                    with path.open("rb") as f:
                        value = hashlib.file_digest(f, "sha256").hexdigest()
                    kind = "100755" if mode & stat.S_IXUSR else "100644"
                else:
                    raise ValueError(f"Unknown source entry {path}")
                record = [kind, value, path.relative_to(root).as_posix()]
                raw = (json.dumps(record, separators=(",", ":")) + "\n").encode()
                archive.write(raw)
                digest.update(raw)
                count += 1
        visit(Path(root))
    result = {"entries": count, "sha256_uncompressed": digest.hexdigest()}
    print(target.name, result, flush=True)
    return result
