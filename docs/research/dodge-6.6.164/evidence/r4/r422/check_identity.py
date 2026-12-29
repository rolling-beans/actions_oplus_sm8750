"""Offline exercise of the R4.22 identity checks with the two recorded kernel images."""
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads((HERE.parent / path).read_bytes())


def extract(path, profile):
    blob = Path(path).read_bytes()
    if hashlib.sha256(blob).hexdigest() != profile["image_sha256"]:
        raise ValueError("unexpected source image")
    note = profile["notes"]
    first = note["note_start"]
    btf = note["btf_offset"]
    config = profile["ikconfig"]
    # The offset in the identity report points at the 8-byte IKCFG_ST marker.
    start = config["offset"] + 8
    if blob[start-8:start] != b"IKCFG_ST":
        raise ValueError("IKCONFIG marker")
    return {
        "notes": blob[first:first + note["note_sequence"]["size"]],
        "btf": blob[btf:btf + note["btf"]["size"]],
        "config.gz": blob[start:start + config["gzip_bytes"]],
    }


def main(shell, path354, path356):
    shell = Path(shell).resolve(strict=True)
    old = extract(path354, read("r42a/identity.json"))
    new = extract(path356, read("r417a/result.json")["identity"])
    observer = (HERE / "observe.sh").read_text()
    script = observer[observer.index("stop49()"):observer.index("no_permit49()")]
    script += observer[observer.index('[ "$(digest49 /sys/kernel/notes)'):observer.index('[ "$(getprop ro.crdroid.build.version)"')]
    for original, relative in [("/sys/kernel/notes", "notes"),
                               ("/sys/kernel/btf/vmlinux", "btf"),
                               ("/proc/config.gz", "config.gz")]:
        script = script.replace(original, relative)
    if gzip.decompress(old["config.gz"]) != gzip.decompress(new["config.gz"]):
        raise ValueError("unexpected config difference")
    if len(new["notes"]) != 84 or len(new["btf"]) != 7116968:
        raise ValueError("unexpected size")
    tests = [
        ("356", new, ""),
        ("354", old, "NOTES"),
        ("354_BTF", dict(new, btf=old["btf"]), "BTF"),
        ("modified_config", dict(new, **{"config.gz": gzip.compress(b"changed")}), "IKCONFIG"),
        ("truncated_gzip", dict(new, **{"config.gz": new["config.gz"][:-4]}), "CONFIG_READ"),
    ]
    with tempfile.TemporaryDirectory() as work:
        for name, case, reason in tests:
            for filename, content in case.items():
                (Path(work) / filename).write_bytes(content)
            r = subprocess.run([shell, "-s"], cwd=work, input=script, capture_output=True, text=True)
            expected = (1, "R422 STOP " + reason) if reason else (0, "")
            if (r.returncode, r.stdout.strip()) != expected:
                raise RuntimeError((name, r.returncode, r.stdout, r.stderr))
            print(name, reason or "MATCH")


if __name__ == "__main__":
    main(*sys.argv[1:])
