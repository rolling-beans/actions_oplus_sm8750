"""Inspect the #354 pre-AVB boot payload offline. No signing, installer, partition or device operations."""
import argparse
import json
from pathlib import Path
import struct
import sys
import tempfile

import aosp
from aosp import HERE, read, require, sha
sys.path.insert(0, str(HERE.parent / "r42a"))
import check_354 as prev
from check_354 import r42, load

boot = r42.boot
PAGE = boot.PAGE
STOCK = HERE.parent / "r41/originals.json"
INPUT = prev.HERE / "review.json"
IMAGE = "9f1bd94878939dffad35d1847a9ef6ce0b0fdb3b3b7c5f304b737c86a10627df"
PRE_AVB = "525d1d6babecfd532fba6fcf8208eba010cc0d5eb551c40441a6761269834e63"


def original_header():
    # The complete #37 header page can be reproduced without redistributing any ROM bytes.
    h = struct.pack("<8s9I", b"ANDROID!", boot.BOOT_KERNEL, 0, 0x220001ac, 1584, 0, 0, 0, 0, 4)
    h = h.ljust(PAGE, b"\0")
    require(sha(h) == boot.HEADER, "original boot header digest")
    return h


def check_payload(blob, header, image):
    require(sha(header) == boot.HEADER and len(header) == PAGE, "not the stock header")
    info = load(INPUT)["image"]
    require(len(image) == info["bytes"] and sha(image) == info["sha256"] == IMAGE,
            "wrong kernel")
    layout = boot.plan(len(image))
    end = layout["avb_original_bytes"]
    require(len(blob) == end and end % PAGE == 0, "pre-AVB end")
    require(blob[:8]+blob[12:PAGE] == header[:8]+header[12:], "unexpected header fields")
    require(struct.unpack_from("<I", blob, 8)[0] == len(image), "kernel_size")
    require(memoryview(blob)[PAGE:PAGE+len(image)] == image, "kernel content")
    require(not any(blob[PAGE+len(image):]), "padding")
    require(sha(blob) == PRE_AVB, "candidate digest")
    # Only for the existing R4.2 layout parser, never save a zero-filled partition.
    scratch = blob.ljust(boot.BOOT_SIZE, b"\0")
    require(boot.payload(scratch, image) == layout, "R4.2 layout")
    try:
        boot.envelope(scratch, end)
    except ValueError as exc:
        require(str(exc) == "AVB footer", "unexpected failure")
    else:
        raise ValueError("unexpected envelope")
    delta = [i for i in range(PAGE) if header[i] != blob[i]]
    return dict(sha256=sha(blob), bytes=len(blob), header_sha256=sha(blob[:PAGE]),
                changed_header_bytes=delta, kernel_sha256=sha(image), kernel_bytes=len(image),
                padding_bytes=len(blob)-len(image)-PAGE, layout=layout, avb_footer=False,
                signature_verified=False, packaged_partition=False)


def construct(header, image):
    require(len(header) == PAGE and sha(header) == boot.HEADER, "original header required")
    require(sha(image) == IMAGE, "wrong kernel")
    data = header[:8] + struct.pack("<I", len(image)) + header[12:] + image + bytes(-len(image) % PAGE)
    return data, check_payload(data, header, image)


def compare_avb(blob, stock_vbmeta):
    require(sha(blob) == PRE_AVB and sha(stock_vbmeta) == boot.STOCK_VBMETA,
            "candidate or stock vbmeta")
    aux = stock_vbmeta[832:]
    tag, count, size = struct.unpack_from(">3Q", aux)
    require((tag, count, size) == (2, 184, 36614144) and aux[24:56].rstrip(b"\0") == b"sha256"
            and struct.unpack_from(">4I", aux, 56) == (4, 32, 32, 0) and aux[132:136] == b"boot",
            "stock boot hash descriptor")
    require(sha(aux[496:1528]) == boot.BOOT_KEY, "ROM signing key identity")
    def salted(raw):
        return sha(aux[136:168] + raw)

    # Check both the old hash coverage and the entire new payload. No metadata modifications.
    match = [salted(part) == aux[168:200].hex() for part in (blob[:size], blob)]
    require(match == [False, False] and size < len(blob), "unexpected stock hash match")
    return dict(original_vbmeta_sha256=sha(stock_vbmeta), original_covered_bytes=size,
                new_covered_bytes=len(blob), increase=len(blob)-size,
                original_length_matches=False, digest_matches_at_original_length=match[0],
                digest_matches_at_new_length=match[1], original_key_sha256=boot.BOOT_KEY,
                original_chain_valid_for_candidate=False, loader_decision=None)


def receipts():
    ci, report, identity = (load(prev.HERE / n) for n in ("ci.json", "review.json", "identity.json"))
    require(sha(read(prev.HERE / "ci.json")) == prev.CI and
            sha(read(prev.HERE / "identity.json")) == prev.IDENTITY, "previous receipts")
    prev.controls(ci, report, identity)
    require(sha(read(STOCK)) == boot.ORIGINALS and sha(original_header()) == boot.HEADER,
            "originals")
    return ci, report, identity


def replay(diag_zip, review_zip, tools, stock_info, candidate=None):
    ci, report, fp = receipts()
    if stock_info.is_dir():
        source = read(stock_info / "boot.img", boot.BOOT_SIZE)
        require(sha(source) == load(STOCK)["boot"]["sha256"], "wrong original boot")
        header, vbmeta = source[:PAGE], boot.envelope(source, 36614144)
    else:
        # Also works on two SHA-256-pinned, non-executable slices of the original.
        header = read(stock_info, PAGE)
        vbmeta = read(stock_info.with_suffix(".vbmeta"), 2368)
    require(header == original_header() and sha(vbmeta) == boot.STOCK_VBMETA, "stock inputs")
    with tempfile.TemporaryDirectory() as work:
        d, rev = Path(work)/"diag", Path(work)/"review"
        for path, dest, kind, unpack in [(diag_zip, d, "diag", prev.prev.unpack),
                                         (review_zip, rev, "review", prev.unpack_review)]:
            meta = ci["artifacts"][kind]
            require(unpack(path, meta, dest) == meta["entries"], "ZIP members")
        r42.replay.files(d, ci["artifacts"]["diag"]["entries"])
        r42.replay.files(rev, ci["artifacts"]["review"]["entries"])
        require(r42.verify(d, rev, prev.WHO) == report, "R4.2")
        image = read(rev / "Image")
        require(prev.ident.fingerprint(image, d, report) == fp, "R4.2a")
        data, info = construct(header, image)
        compare = aosp.compare(tools, image, data)
        avb = compare_avb(data, vbmeta)
        if candidate is not None:
            require(read(candidate, len(data)) == data, "candidate mismatch")
    return dict(head=prev.HEAD, run=prev.RUN, attempt=1, review_sha256=sha(read(INPUT)),
                stock_boot_sha256=load(STOCK)["boot"]["sha256"], stock_header_sha256=sha(header),
                required_clean_init_boot_sha256=load(STOCK)["init_boot"]["sha256"],
                pre_avb=info, comparison=compare, avb=avb, status="REVIEW_REQUIRED", boot_allowed=False,
                release_allowed=False, boot_tested=False, flashable=False)


def check_records(run, stock):
    image = load(INPUT)
    data = run["pre_avb"]
    original, rt = load(STOCK), run["comparison"]["explicit"]
    for key in ["boot", "init_boot"]:
        p = stock["pair"][key]
        require(p["partition_sha256"] == original[key]["sha256"]
                and p["partition_bytes"] == original[key]["bytes"] and p["roundtrip"] is True
                and p["metadata"] == aosp.METADATA and p["empty_cmdline"] is True
                and p["kernel_bytes"] == original[key]["kernel"]
                and p["ramdisk_bytes"] == original[key]["ramdisk"], "stock " + key)
    require(stock["pair"]["boot"]["header_sha256"] == boot.HEADER
            and stock["pair"]["boot"]["vbmeta_sha256"] == boot.STOCK_VBMETA
            and stock["binding"]["boot_key_sha256"] == boot.BOOT_KEY
            and stock["binding"]["vbmeta_sha256"] == original["vbmeta"]["sha256"]
            and stock["binding"]["init_boot_hash_verified_bytes"] == 2764800
            and stock["binding"]["top_signature_verified"] is True
            and stock["binding"]["original_flags"] == 3 and stock["binding"]["device_trust"] is None
            and stock["binding"]["boot_chain_location"] == 4 and stock["init_boot_paths"] == 36
            and stock["init_boot_ko"] == [] and stock["avbtool_stock_boot_verified"] is True,
            "stock proof")
    require(run["head"] == prev.HEAD and run["run"] == prev.RUN and run["attempt"] == 1
            and run["review_sha256"] == sha(read(INPUT)) and data["kernel_sha256"] == IMAGE
            and image["image"]["sha256"] == IMAGE and run["stock_header_sha256"] == boot.HEADER
            and run["stock_boot_sha256"] == original["boot"]["sha256"]
            and run["required_clean_init_boot_sha256"] == original["init_boot"]["sha256"], "lineage")
    require(data["sha256"] == rt["sha256"] == PRE_AVB and rt["roundtrip"] is True
            and data["changed_header_bytes"] == [9, 10] and rt["metadata"] == aosp.METADATA
            and run["comparison"]["default_header_delta"] == [16, 17, 19]
            and data["layout"] == image["planned_layout"] == boot.plan(data["kernel_bytes"])
            and data["bytes"] == rt["bytes"] == data["layout"]["avb_original_bytes"]
            and data["bytes"] == PAGE + image["image"]["bytes"] + data["padding_bytes"], "layout")
    avb = run["avb"]
    require(avb["original_covered_bytes"] == stock["pair"]["boot"]["bytes"] == 36614144
            and avb["new_covered_bytes"] == data["bytes"] and avb["increase"] == 8155136
            and avb["original_key_sha256"] == boot.BOOT_KEY and avb["original_vbmeta_sha256"] == boot.STOCK_VBMETA
            and all(avb[k] is False for k in ("original_length_matches", "digest_matches_at_original_length",
                                              "digest_matches_at_new_length", "original_chain_valid_for_candidate")),
            "old signature or descriptor")
    require(run["status"] == "REVIEW_REQUIRED" and avb["loader_decision"] is None
            and all(run[k] is False for k in ("release_allowed", "boot_allowed", "boot_tested", "flashable"))
            and all(stock[k] is False for k in ("release_allowed", "boot_allowed", "boot_tested"))
            and all(data[k] is False for k in ("avb_footer", "signature_verified", "packaged_partition")), "scope")


def check_git():
    receipts()
    require(sha(read(HERE / "tools.json")) == "9e684e0eed92f54ffb4bac1ed268afd2afed0c3db9c4906700123398de32ae2f"
            and sha(read(HERE / "candidate.json")) == "f7ad944940da2bc1a1b24ce6854555cfe31771f931add4e5325766ca23f9004d"
            and sha(read(HERE / "stock.json")) == "66d9ada29ecb6d2c6bd237a4d2bc00d4f8ea29ada028faa439ed598384998a10",
            "stored results")
    check_records(load(HERE / "candidate.json"), load(HERE / "stock.json"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay", type=Path, nargs=4, metavar=("DIAG", "REVIEW", "TOOLS", "STOCK"))
    cli.add_argument("--candidate", type=Path, help="read-only comparison, requires --replay")
    args = cli.parse_args()
    require(not args.candidate or args.replay, "expected --replay")
    check_git()
    if args.replay:
        require(replay(*args.replay, args.candidate) == load(HERE / "candidate.json"), "replay")
    print("R4.3", "ZIPs and payload" if args.replay else "Git receipts",
          "OK. PRE_AVB, REVIEW_REQUIRED, boot_allowed=false")
