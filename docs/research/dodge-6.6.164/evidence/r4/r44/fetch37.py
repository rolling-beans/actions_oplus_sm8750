#!/usr/bin/env python3
"""Read only stock boot + init_boot from crDroid dodge #37. No device interface."""
import argparse
import bz2
from hashlib import file_digest, sha256
from http.client import HTTPException
import lzma
from pathlib import Path
import stat
from urllib.request import build_opener, HTTPRedirectHandler, Request

URL = "https://downloads.sourceforge.net/project/crdroid/dodge/13.x/crDroidAndroid-17.0-20261222-dodge-v13.2.zip"
ZIP_BYTES = 3318407812
ZIP_HASH = "f79afcc66cc692683e8eb5a7766c4181138f9ea81354937b0f6aaf61b646c27a"
BLOCK = 2 << 20
# Absolute ZIP offset, packed bytes, SHA-256 of range and raw partition,
# ordered REPLACE_XZ lengths, then REPLACE_BZ lengths. Each emits one 2 MiB extent.
PARTS = {
    "boot": (
        1542860, 10959250,
        "c637a245ac4a87b4834abeac74f26e10129e7d55eb50944abaf7bf19685e2192",
        "d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e",
        (736076, 790080, 799016, 762008, 780168, 800880, 764860, 799008, 585236,
         602252, 723276, 601720, 486820, 511244, 521432, 342140, 200012, 151548),
        (48,) * 29 + (82,),
    ),
    "init_boot": (
        33266557, 2154315,
        "f44f832bed065ff588716c9007f02531cb118a24ee3936ff3f36081fd42132f1",
        "8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07",
        (1591540, 562648), (48, 79),
    ),
}


def need(ok, what):
    if not ok:
        raise ValueError(what)


class TLSOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        need(newurl.lower().startswith("https://"), "HTTP redirect refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def receive(r, span, length):
    need(r.status == 206, f"HTTP {r.status}, expected 206. Try --ota with the full ZIP")
    need(r.headers.get("Content-Range") == f"bytes {span}/{ZIP_BYTES}", "Content-Range")
    need(r.headers.get("Content-Encoding", "identity") == "identity", "Content-Encoding")
    data = r.read(length + 1)
    need(len(data) == length, "range size")
    return data


def download(offset, length):
    span = f"{offset}-{offset + length - 1}"
    request = Request(URL, headers={"Range": "bytes=" + span, "Accept-Encoding": "identity",
                                    "User-Agent": "Dodge-check/1.0"})
    with build_opener(TLSOnly()).open(request, timeout=90) as r:
        return receive(r, span, length)


def check_file(path, size, digest):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size == size, f"{path.name} type or size")
    with path.open("rb") as f:
        need(file_digest(f, "sha256").hexdigest() == digest, f"{path.name} SHA-256")


def blocks(name, data):
    _, length, digest, _, xz, bz = PARTS[name]
    need(len(data) == length == sum(xz + bz), name + " packed size")
    need(sha256(data).hexdigest() == digest, name + " packed SHA-256")
    pos = 0
    for sizes, dec in ((xz, lzma.decompress), (bz, bz2.decompress)):
        for count in sizes:
            block = dec(data[pos:pos + count])
            need(len(block) == BLOCK, name + " extent")
            yield block
            pos += count


def verify(folder):
    for name, (_, _, _, digest, xz, bz) in PARTS.items():
        check_file(folder / (name + ".img"), BLOCK * (len(xz) + len(bz)), digest)


def run(output=None, ota=None):
    if output is not None:
        need(output.parent.is_dir() and not output.exists() and not output.is_symlink(),
             "output must be a NEW directory in an existing folder")
    if ota is not None:
        check_file(ota, ZIP_BYTES, ZIP_HASH)
    packed = {}
    for name, (offset, length, _, digest, xz, bz) in PARTS.items():
        if ota is None:
            data = download(offset, length)
        else:
            with ota.open("rb") as f:
                f.seek(offset)
                data = f.read(length)
        h = sha256()
        for block in blocks(name, data):
            h.update(block)
        need(h.hexdigest() == digest, name + " raw SHA-256")
        print(name + ".img", (len(xz) + len(bz)) * BLOCK, digest, flush=True)
        packed[name] = data
    # No output until both partitions match. Never reopen existing files for writing.
    if output is not None:
        output.mkdir(mode=0o700)
        for name, data in packed.items():
            with (output / (name + ".img")).open("xb") as f:
                for block in blocks(name, data):
                    f.write(block)
        verify(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="NEW directory for verified originals")
    mode.add_argument("--test", action="store_true", help="decode in memory only")
    mode.add_argument("--verify", type=Path, help="check a local pair, offline")
    parser.add_argument("--ota", type=Path, help="full local #37 ZIP instead of HTTPS")
    args = parser.parse_args()
    try:
        if args.verify is not None:
            need(args.ota is None, "--verify cannot be combined with --ota")
            verify(args.verify)
        else:
            run(args.out, args.ota)
        print("PASS dodge #37", "memory only" if args.test else "stock pair verified")
    except (HTTPException, EOFError, OSError, ValueError, lzma.LZMAError) as err:
        parser.exit(1, f"STOP: {err}\n")


if __name__ == "__main__":
    main()
