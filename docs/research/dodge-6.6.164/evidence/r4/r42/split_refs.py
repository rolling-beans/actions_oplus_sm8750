#!/usr/bin/env python3
"""Check direct numeric BTF references to the three array IDs. No module loading."""
from pathlib import Path
import json
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "r3/r33"))
from compare_btf import IMAGES, MODULES, btf_section, digest, need, read_btf


TARGETS = {4508, 4516, 65127}


def inspect(root):
    hashes, refs = {}, {}
    for part, count in (("system_dlkm", 95), ("vendor_dlkm", 498)):
        image = root / (part + ".img")
        need(image.is_file() and not image.is_symlink() and digest(image.read_bytes()) == IMAGES[part], part)

        def dump(*args):
            return subprocess.check_output(["dump.erofs", *args, image])

        listing = dump("--ls", "--path=/lib/modules").decode()
        names = [s.split()[-1] for s in listing.splitlines() if s.endswith(".ko")]
        need(len(names) == count, "module count")
        for file in sorted(names):
            need("/" not in file and file not in hashes, "module name")
            data = dump("--cat", "--path=/lib/modules/" + file)
            hashes[file] = digest(data)
            local = []
            read_btf(btf_section(data), split=True, collect=local)
            direct = {t for _, _, edges in local for t in edges if t in TARGETS}
            if direct:
                refs[file] = sorted(direct)
    combined = digest("".join(f"{k} {v}\n" for k, v in sorted(hashes.items())).encode())
    need(combined == MODULES, "DLKM set")
    return dict(count=len(hashes), modules_sha256=combined, target_ids=sorted(TARGETS),
                direct_references=refs, module_load_tested=False)


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1])), indent=2, sort_keys=True))
