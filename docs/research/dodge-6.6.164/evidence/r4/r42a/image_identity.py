#!/usr/bin/env python3
"""Read a verified arm64 Image. Correlate kernel notes, banners, .BTF and IKCONFIG."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import zlib

HERE = Path(__file__).resolve().parent
RELEASE = b"6.6.164-palaziks-ShiftPorts"


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def entry(data):
    return dict(size=len(data), sha256=digest(data))


def occurrences(data, key):
    need(bool(key), "empty marker")
    return [m.start() for m in re.finditer(re.escape(key), data)]


def unique(data, key):
    p = data.find(key)
    need(p >= 0 and data.find(key, p+1) == -1, "missing or ambiguous " + key[:12].hex())
    return p


def image_bounds(raw):
    """Cross-check two independent length fields in this build's arm64 and PE32+ headers."""
    need(len(raw) >= 4096 and raw[:2] == b"MZ" and raw[56:60] == b"ARM\x64"
         and not any(raw[32:56]), "arm64 header")
    offset, memory, flags = struct.unpack_from("<3Q", raw, 8)
    pe, = struct.unpack_from("<I", raw, 60)
    need(pe == 64 and offset == 0 and flags == 10, "arm64 flags or PE offset")
    magic, machine, count, size = struct.unpack_from("<4sHH12xH", raw, pe)
    opt = pe+24
    need((magic, machine, count, size) == (b"PE\0\0", 0xaa64, 2, 160)
         and struct.unpack_from("<H", raw, opt)[0] == 0x20b, "PE header")
    segment, alignment = struct.unpack_from("<II", raw, opt+32)
    total, header = struct.unpack_from("<II", raw, opt+56)
    need((segment, alignment) == (65536, 512) and total == memory and header == segment,
         "memory size or alignment")
    table = opt+size
    pos = header
    sections = {}
    for i, label in enumerate([".text", ".data"]):
        name, virtual, va, length, off = struct.unpack_from("<8sIIII", raw, table+40*i)
        need(name == label.encode().ljust(8, b"\0") and off == va == pos and pos % segment == 0
             and 0 < length <= virtual and length % alignment == 0
             and (i == 1 or length == virtual), "section " + label)
        sections[label] = dict(offset=pos, file_bytes=length, memory_bytes=virtual)
        pos += length
    need(pos == len(raw) and off+virtual == memory, "file or memory end")
    return dict(header_bytes=header, sections=sections, file_bytes=pos, memory_bytes=memory)


def cmdline_copies(raw, expected, bounds):
    """R4.2a and historical controls have a literal in each PE section."""
    need(expected and b"\0" not in expected, "expected cmdline")
    key = expected+b"\0"
    hits = occurrences(raw, key)
    need(len(hits) == 2, "command line copies")
    copies = {}
    for label, pos in zip((".text", ".data"), hits):
        area = bounds["sections"][label]
        start = area["offset"]
        need(start <= pos and pos + len(key) <= start + area["file_bytes"]
             and raw[pos-1] == 0, "command line section " + label)
        copies[label] = pos
    tag = b"module_blacklist="
    if tag in expected:
        need(occurrences(raw, tag) == [p+expected.index(tag) for p in hits], "other blacklist literal")
    return copies


def notes_at_btf(data, btf):
    """For this kernel layout .notes ends at .BTF. Reject ambiguous input."""
    need(len(btf) >= 24 and btf.startswith(struct.pack("<HBBII", 0xeb9f, 1, 0, 24, 0)), "BTF header")
    type_len, str_off, str_len = struct.unpack_from("<3I", btf, 12)
    need(type_len == str_off and 24+str_off+str_len == len(btf), "BTF size")
    p = unique(data, btf)
    # ELF32 notes use 4-byte alignment on this arm64 kernel. BUILD_SALT is empty.
    salt = struct.pack("<3I", 6, 1, 0x100) + b"Linux\0\0\0" + bytes(4)
    lto = struct.pack("<3I", 6, 4, 0x101) + b"Linux\0\0\0" + struct.pack("<I", 1)
    gnu = struct.pack("<3I", 4, 20, 3) + b"GNU\0"
    start = p - len(salt) - len(lto) - len(gnu) - 20
    need(start >= 0 and p % 4 == 0 and data[start:p-20] == salt+lto+gnu, "notes before BTF")
    found = occurrences(data, gnu)
    pos = start + len(salt) + len(lto)
    need(pos in found and any(data[p-20:p]), "GNU build ID")
    return dict(btf_offset=p, btf=entry(btf), note_start=start,
                note_sequence=entry(data[start:p]), gnu_candidates=found, gnu_note_offset=pos,
                gnu_build_id=data[p-20:p].hex())


def banners(data, release=RELEASE, expected_pair=b"runner@dodge-builder"):
    """Match both weak and final definitions. No use of the first matching prefix alone."""
    info = json.loads((HERE.parent / "r42/versions.json").read_bytes())
    cc = info["cc"].encode()
    ld = info["ld"].split(" (compatible with ")[0].encode()
    compiler = cc + b", " + ld

    def cstring(offset):
        end = data.index(b"\0", offset, offset+1024)
        return data[offset:end+1]

    proc = unique(data, b"%s version %s (")
    line = cstring(proc)
    pair = line.split(b" (", 1)[1].split(b")", 1)[0]
    user, host = pair.split(b"@")
    if expected_pair is not None:
        need(pair == expected_pair, "unexpected builder")
    common = b" (" + pair + b") (" + compiler + b") "
    need(line == b"%s version %s" + common + b"%s\n\0", "proc banner")
    prefix = b"Linux version " + release + common
    hits = occurrences(data, prefix)
    need(len(hits) == 2, "expected two Linux banners")
    versions = {pos: cstring(pos)[len(prefix):] for pos in hits}
    weak = [p for p in hits if versions[p] == b"# SMP PREEMPT \n\0"]
    final = [p for p in hits if re.fullmatch(rb"#1 SMP PREEMPT [ -~]{28}\n\0", versions[p])]
    need(len(weak) == len(final) == 1, "weak and final versions")
    chosen = [proc, weak[0], final[0]]
    return dict(offsets=chosen, array_sizes=[len(cstring(i)) for i in chosen],
                field_lengths=[len(user), len(host), len(compiler), len(versions[weak[0]])-2,
                               len(versions[final[0]])-2],
                final_version=versions[final[0]][:-2].decode("ascii"),
                final_sha256_including_nul=digest(cstring(final[0])))


def ikconfig(data, expected):
    start = unique(data, b"IKCFG_ST\x1f\x8b")
    stream = zlib.decompressobj(16 + zlib.MAX_WBITS)
    payload = data[start+8:start+8+(1 << 20)]
    cfg = stream.decompress(payload, len(expected)+1)
    need(stream.eof and stream.unused_data.startswith(b"IKCFG_ED") and cfg == expected, "IKCONFIG")
    size = len(payload)-len(stream.unused_data)
    lines = cfg.splitlines()
    for line in (b'CONFIG_BUILD_SALT=""', b"CONFIG_LTO=y", b"CONFIG_LTO_CLANG_THIN=y",
                 b"# CONFIG_ZRAM_WRITEBACK is not set", b"CONFIG_ZRAM=y", b"CONFIG_ZSMALLOC=y",
                 b'CONFIG_ZRAM_DEF_COMP="lzo-rle"', b"CONFIG_HZ=250", b"CONFIG_SWAP=y"):
        need(lines.count(line) == 1, "missing or duplicate " + line.decode())
    need(not any(s.startswith(b"CONFIG_ZRAM_WRITEBACK=") for s in lines), "conflicting writeback")
    return dict(offset=start, gzip_bytes=size, raw=entry(cfg))


def module_cert(raw, trust):
    """Reparse the embedded DER with cryptography independently of the CI openssl CLI."""
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    start = trust["image_list_offset"]
    cert, = trust["certificates"]
    end = start + cert["bytes"]
    stop = start + trust["list_size"]
    need(0 < start < end <= stop <= len(raw) and stop-end == trust["module_padding"]
         and not any(raw[end:stop]) and digest(raw[start:stop]) == trust["list_sha256"],
         "embedded certificate list")
    der = raw[start:end]
    obj = x509.load_der_x509_certificate(der)
    spki = obj.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
    need(der == obj.public_bytes(Encoding.DER) and digest(der) == cert["der_sha256"]
         and digest(spki) == cert["spki_sha256"], "embedded public key")
    return dict(offset=unique(raw, der), der=entry(der), spki_sha256=digest(spki))


def fingerprint(raw, diag, review):
    need(len(raw) == review["image"]["bytes"] and digest(raw) == review["image"]["sha256"], "raw Image")
    need(review["kernel_release"] == RELEASE.decode(), "release")
    btf = (diag / "experiment-evidence/vmlinux.btf").read_bytes()
    cfg = (diag / "kout/.config").read_bytes()
    names = banners(raw)
    need(names["array_sizes"] == [369, 409, 438], "banner sizes")
    trust = json.loads((diag / "production-evidence/trust-review.json").read_bytes())
    bounds = image_bounds(raw)
    return dict(image_sha256=digest(raw), notes=notes_at_btf(raw, btf), banners=names,
                bounds=bounds,
                module_cert=module_cert(raw, trust),
                ikconfig=ikconfig(raw, cfg),
                vermagic_offset=unique(raw, RELEASE+b" "+review["vermagic_suffix"].encode()+b"\0"),
                compiled_cmdline_offsets=cmdline_copies(raw, review["compiled_cmdline"].encode(), bounds),
                runtime_confirmed=False)
