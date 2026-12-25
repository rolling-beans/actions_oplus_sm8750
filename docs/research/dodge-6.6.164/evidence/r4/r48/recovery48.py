"""Static inspection. Read the recovery header and ramdisk on stdin, never extract files."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "r41"))
from recovery import legacy, need, u32

BINARY = "1db32296aee9b6d6f6d0301acbde7dc9531f2dbc67dd47cb397f2ed046482253"
RAMDISK = 20581596


def inspect(stream):
    h = stream.read(4096)
    need(h[:8] == b"ANDROID!" and u32(h, 8) == 0 and u32(h, 12) == RAMDISK
         and u32(h, 40) == 4, "recovery header")
    part = stream.read(RAMDISK)
    need(len(part) == RAMDISK, "short input")
    raw = legacy(part)
    need(len(raw) == 42851072, "unexpected size")
    cursor, count, fstabs, binaries = 0, 0, {}, []
    while True:
        need(raw[cursor:cursor+6] == b"070701", "newc")
        n, size = (int(raw[cursor+i:cursor+i+8], 16) for i in (94, 54))
        cursor += 110
        need(n and raw[cursor+n-1] == 0, "name length")
        path = raw[cursor:cursor+n-1].decode()
        if path == "TRAILER!!!":
            break
        count += 1
        cursor = (cursor+n+3) & ~3
        data = raw[cursor:cursor+size]
        need(len(data) == size, "member length")
        cursor = (cursor+size+3) & ~3
        if path == "system/bin/recovery":
            binaries.append(data)
        if "fstab" in path and 0 < size < 262144:
            fstabs[path] = [line.decode().split() for line in data.splitlines()
                            if b"usbotg" in line and not line.lstrip().startswith(b"#")]
    binary, = binaries
    need(count == 663 and sha256(binary).hexdigest() == BINARY, "R4.4 binary")
    labels = ["Apply from ADB", "Choose from ", "Choose from virtiofs", "Apply update",
              "Install Image", "OrangeFox", "TWRP", "META-INF/com/google/android/update-binary",
              "Signature verification failed", "Installing update...", "ADB Sideload"]
    return dict(binary_sha256=BINARY, ramdisk_sha256=sha256(part).hexdigest(), entries=count,
                markers={k: k.encode() in binary for k in labels}, fstabs=fstabs,
                usb_media_seen=None, offline_restore_proven=False, recovery_started=False)


if __name__ == "__main__":
    print(json.dumps(inspect(sys.stdin.buffer), indent=2))
