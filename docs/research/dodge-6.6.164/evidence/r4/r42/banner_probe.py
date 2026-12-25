#!/usr/bin/env python3
"""Measure string lengths in a userspace C program. Inspect the old artifact as data only."""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
RELEASE = "6.6.164-palaziks-ShiftPorts"
BUILD_USER = "runner"
PROPOSED = "dodge-builder"
ARCHIVE = "c5d1ccc3b1eb039950ad6ca3322b6612fb5e23a1187d3711ed73928a8092b036"
OLD = "fef1af19e49bfd3b070a711af1ed2f0478d6af5d109292d7537dcfed04c9d63f"


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


def versions():
    tools = read("versions.json")
    return tools["cc"], tools["ld"]


def get_arrays(tree):
    files = read("banner-sources.json")
    need(files["scripts/mkcompile_h"] == "90168d5d196c13754ce9ee3ad6abdd258ec4cab3fd2b70993f74b60308bd79fd",
         "mkcompile_h identity")
    sources = {path: (tree / path).read_bytes() for path in files}
    need({k: digest(v) for k, v in sources.items()} == files, "prepared sources")

    def definition(name, file):
        text = sources[file].decode()
        start = text.index("const char " + name + "[] =")
        return text[start:text.index(";", start)+1]

    proc = definition("linux_proc_banner", "init/version.c")
    banner = definition("linux_banner", "init/version-timestamp.c")
    return sources["scripts/mkcompile_h"], proc, banner


def experiment(tree):
    script, proc, banner = get_arrays(tree)
    cc, ld = versions()
    results = []
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        # Reproduce the first line of the pinned linker, not the host's compiler identity.
        stub = root / "show-ld"
        stub.write_text("#!/bin/sh\nprintf '%s\\n' \"$REVIEW_LD\"\n")
        stub.chmod(0o700)
        for extra in (0, 1, 2):
            env = dict(os.environ, KBUILD_BUILD_USER=BUILD_USER, KBUILD_BUILD_HOST=PROPOSED + "x"*extra,
                       REVIEW_LD=ld)
            compile_h = sp.check_output(["sh", "-s", "--", "arm64", cc, str(stub)],
                                        input=script, env=env, cwd=root).decode()
            code = compile_h + f'\n#include <stdio.h>\n#define UTS_RELEASE "{RELEASE}"\n'
            # init/Makefile, SMP and PREEMPT, empty auto values in the weak first definition.
            code += '#define UTS_VERSION "# SMP PREEMPT "\n' + proc + "\n"
            code += '#define linux_banner temporary\n' + banner + '\n#undef linux_banner\n'
            code += '#undef UTS_VERSION\n#define UTS_VERSION "#1 SMP PREEMPT Fri Dec 25 10:00:00 UTC 2026"\n'
            code += banner + r"""
int main(void) {
    printf("%zu %zu %zu\n", sizeof(linux_proc_banner), sizeof(temporary), sizeof(linux_banner));
    return 0;
}
"""
            sp.run(["gcc", "-std=c11", "-Werror", "-x", "c", "-", "-o", "measure"],
                   cwd=root, input=code, text=True, check=True)
            sizes = list(map(int, sp.check_output([root / "measure"]).split()))
            need(sizes == [369+extra, 409+extra, 438+extra], "model")
            results.append(dict(host_bytes=13+extra, array_bytes=sizes))
    return dict(controlled_inputs={"user": BUILD_USER, "host_base": PROPOSED, "release": RELEASE},
                compiler=len(cc), linker_after_filter=len(ld.split(" (compatible with ")[0]),
                trials=results, actual_352_353_hostname_observed=False)


def historical(path):
    raw = path.read_bytes()
    need(digest(raw) == ARCHIVE, "archive 348")
    with ZipFile(io.BytesIO(raw)) as z:
        outer, = z.infolist()
        with ZipFile(io.BytesIO(z.read(outer))) as nested:
            data = nested.read("Image")
            need(digest(data) == OLD, "Image 348")
            has_zram = "zram.zip" in nested.namelist()

    def offsets(prefix):
        return [x.start() for x in re.finditer(re.escape(prefix), data)]

    def string(pos):
        return data[pos:data.index(b'\0', pos, pos+1024)]

    proc, = offsets(b"%s version %s (")
    temp, final = offsets(b"Linux version 6.6.144-palaziks-ShiftPorts (")
    strings = [string(p) for p in (proc, temp, final)]
    cc, ld = versions()
    vendor = (cc + ", " + ld.split(" (compatible with ")[0]).encode()
    user, host = strings[0].split(b" (")[1].split(b")")[0].split(b"@")
    need(all(vendor in x for x in strings) and user == BUILD_USER.encode(), "tool identity")
    need(strings[1].endswith(b"# SMP PREEMPT \n") and b") #1 SMP PREEMPT " in strings[2], "versions")
    btf, = offsets(struct.pack("<HBBII", 0xeb9f, 1, 0, 24, 0))
    head, t, n, s, m = struct.unpack_from("<5I", data, btf+4)
    need(head == 24 and not t and n == s and btf+head+s+m <= len(data), "BTF geometry")
    notes = offsets(struct.pack("<III", 4, 20, 3) + b"GNU\0")
    selected, = (pos for pos in notes if pos+36 == btf)
    return dict(run=50615834196, artifact_id=17361614752, archive_sha256=ARCHIVE, image_sha256=OLD,
                banner_offsets=[proc, temp, final], array_bytes=[len(x)+1 for x in strings],
                user_bytes=len(user), host_bytes=len(host), matching_tool_strings=True,
                gnu_candidates=notes, immediately_before_btf=selected, btf_offset=btf,
                nested_zram_zip=has_zram, device_identity_inferred=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tree", type=Path)
    ap.add_argument("archive348", type=Path)
    args = ap.parse_args()
    print(json.dumps(dict(model=experiment(args.tree), old=historical(args.archive348)), indent=2))
