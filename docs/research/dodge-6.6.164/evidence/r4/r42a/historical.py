#!/usr/bin/env python3
"""Control the image identity procedure against two archived .144 binaries. Never run their contents."""
import io
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile
import zlib

import image_identity as ident
from image_identity import HERE, need, digest

INPUTS = {
    "343": (50494932768, 17312679118, "311d38d0190c6975f987b8ed6a470dd09fcfc0cd90ecc5eafccb7131344ebeff",
            "b3d70caadb04fa6899d22a79910d5a85e4c954e467e078a55792e700b112b91f"),
    "348": (50615834196, 17361614752, "c5d1ccc3b1eb039950ad6ca3322b6612fb5e23a1187d3711ed73928a8092b036",
            "fef1af19e49bfd3b070a711af1ed2f0478d6af5d109292d7537dcfed04c9d63f"),
}


def examine(label, path):
    run, artifact, archive, image = INPUTS[label]
    raw = path.read_bytes()
    need(digest(raw) == archive, "historical archive")
    with ZipFile(io.BytesIO(raw)) as z:
        outer, = z.infolist()
        with ZipFile(io.BytesIO(z.read(outer))) as nested:
            data = nested.read("Image")
    need(digest(data) == image, "historical Image")
    bounds = ident.image_bounds(data)
    declined = {}
    for label2, bad in [("truncated", data[:-1]), ("trailing_byte", data+b"\0"),
                        ("cleared_memory_size", data[:16]+bytes(8)+data[24:])]:
        try:
            ident.image_bounds(bad)
        except ValueError as exc:
            declined[label2] = str(exc)
        else:
            raise ValueError("missed negative control " + label2)
    pos = ident.unique(data, struct.pack("<HBBII", 0xeb9f, 1, 0, 24, 0))
    n = 24+sum(struct.unpack_from("<2I", data, pos+16))
    notes = ident.notes_at_btf(data, data[pos:pos+n])
    start = ident.unique(data, b"IKCFG_ST\x1f\x8b") + 8
    cfg = zlib.decompress(data[start:data.index(b"IKCFG_ED", start)], wbits=31)
    need(cfg == (HERE.parents[1] / "ci/343/kernel.config").read_bytes(), "historical IKCONFIG")
    cmd, = re.findall(rb'^CONFIG_CMDLINE="(.*)"$', cfg, re.M)
    copies = ident.cmdline_copies(data, cmd, bounds)
    run_a = json.loads((HERE.parent / "r41/device/state.json").read_bytes())["running_a"]
    markers = dict(gnu_build_id=notes["gnu_build_id"], btf_sha256=notes["btf"]["sha256"],
                   ikconfig_sha256=digest(cfg))
    audit = (HERE.parents[2] / "Dodge-6.6.164-audit.ru.md").read_text()
    need(all(markers[k] in audit for k in ("gnu_build_id", "btf_sha256")), "recorded BTF or notes")
    match = {k: v == run_a[k] for k, v in markers.items()}
    need(match == dict(gnu_build_id=label == "343", btf_sha256=label == "343", ikconfig_sha256=True),
         "historical comparison")
    need(notes["gnu_note_offset"] != notes["gnu_candidates"][0], "expected historical decoy")
    labels = ident.banners(data, b"6.6.144-palaziks-ShiftPorts", None)
    return dict(run=run, artifact_id=artifact, archive_sha256=archive, image_sha256=image,
                notes=notes, bounds=bounds, negative_controls=declined, compiled_cmdline_offsets=copies,
                banner_sizes=labels["array_sizes"], config_sha256=digest(cfg),
                matches_r41_running_a=match)


if __name__ == "__main__":
    need(len(sys.argv) == 3, "use original workflow ZIPs #343 and #348")
    print(json.dumps({label: examine(label, Path(path)) for label, path in zip(INPUTS, sys.argv[1:])},
                     indent=2, sort_keys=True))
