"""Verify the stock #37 ramdisk metadata and init diagnostics offline, without executing init."""
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r41"))
from recovery import init_payload, legacy, need, u32


def inspect(path):
    ref = json.loads((HERE.parent / "r41/originals.json").read_bytes())["init_boot"]
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size == ref["bytes"], "regular init_boot.img")
    image = path.read_bytes()
    need(sha256(image).hexdigest() == ref["sha256"], "expected original OTA #37")
    items = init_payload(image)
    need(items["init"][2] == ref["init_sha256"], "unexpected init")
    cp = legacy(image[4096:4096+u32(image, 12)])
    i, nodes, binary = 0, {}, None
    while True:
        need(cp[i:i+6] == b"070701", "newc header")
        fields = [int(cp[p:p+8], 16) for p in range(i+6, i+110, 8)]
        mode, uid, gid, size, major, minor, n = (fields[j] for j in (1, 2, 3, 6, 9, 10, 11))
        name = cp[i+110:i+109+n].decode()
        start = (i+110+n+3) & ~3
        if name == "TRAILER!!!":
            break
        if name in ("dev/console", "dev/null", "dev/kmsg", "dev/urandom"):
            need(stat.S_ISCHR(mode) and uid == gid == 0, "expected char device owned by root")
            nodes[name] = [oct(mode), uid, gid, major, minor]
        if name == "init":
            binary = cp[start:start+size]
        i = (start+size+3) & ~3
    need(len(nodes) == 4 and binary is not None, "missing node or init")
    commands = [
        'mount("tmpfs", "/dev", "tmpfs", MS_NOSUID, "mode=0755")',
        'mknod("/dev/kmsg", S_IFCHR | 0600, makedev(1, 11))',
        'mknod("/dev/urandom", S_IFCHR | 0666, makedev(1, 9))',
        'mknod("/dev/null", S_IFCHR | 0666, makedev(1, 3))',
    ]
    for cmd in commands:
        need((cmd + " failed").encode() in binary, "missing diagnostic for " + cmd)
    return dict(nodes_mode_uid_gid_major_minor=nodes, init_sha256=sha256(binary).hexdigest(),
                diagnostic_strings=len(commands), executed=False)


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1])), sort_keys=True))
