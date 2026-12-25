"""Offline geometry/identity test only. No signing service or output image.
Inputs are the exact reviewed R4.3 files. One disposable lab key per run.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

TOOL = "5698656733ef5077d62ee30395b5ad34295a0f170fb1ba570026c760ead83782"
TOP = "486b2d269d1e0dc64385e83a13fac90e635a079419252a73daef16e5639df06a"
CHILD = "9337bb26552aa731841ade1310815da3e0c62150f960e9828529988cc635a2c8"
CHAIN = "7728e30f50bfa5cea165f473175a08803f6a8346642b5aa10913e9d9e6defef6"
PAYLOAD = "525d1d6babecfd532fba6fcf8208eba010cc0d5eb551c40441a6761269834e63"
IMAGE = "9f1bd94878939dffad35d1847a9ef6ce0b0fdb3b3b7c5f304b737c86a10627df"
SIZE = 100663296
N = 44769280
ROLLBACK = 1796083200


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, size, expected):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == size, "input size/type")
    data = path.read_bytes()
    require(len(data) == size and sha(data) == expected, "input SHA-256")
    return data


def signed(avb, data, flags, rollback):
    h = avb.AvbVBMetaHeader(data[:256])
    require((h.algorithm_type, h.public_key_size, h.flags, h.rollback_index, h.rollback_index_location)
            == (2, 1032, flags, rollback, 0), "SHA256_RSA4096 and AVB policy")
    require(avb.verify_vbmeta_signature(h, data), "signed metadata")
    start = 256 + h.authentication_data_block_size
    k, d = start + h.public_key_offset, start + h.descriptors_offset
    return data[k:k+h.public_key_size], avb.parse_descriptors(data[d:d+h.descriptors_size])


def references(avb, top, child):
    _, parent = signed(avb, top, 3, 0)
    chain, = [d for d in parent if isinstance(d, avb.AvbChainPartitionDescriptor)
              and d.partition_name == "boot"]
    stock_key, desc = signed(avb, child, 0, ROLLBACK)
    require((chain.flags, chain.rollback_index_location, sha(chain.public_key)) == (0, 4, CHAIN)
            and chain.public_key == stock_key, "boot authority")
    props = {d.key: d.value.decode() for d in desc if isinstance(d, avb.AvbPropertyDescriptor)}
    require(len(desc) == 4 and len(props) == 3 and
            props["com.android.build.boot.security_patch"] == "2026-09-01", "stock properties")
    return chain, props


def tool(work, *args, fail=None):
    cmd = [sys.executable, "-IB", "avbtool.py", *args]
    p = subprocess.run(cmd, cwd=work, capture_output=True, timeout=60)
    if fail:
        require(p.returncode != 0 and fail in p.stderr, "expected specific AVB rejection")
    else:
        require(p.returncode == 0, p.stderr[-280:])
    return p.stdout


def exercise(tool_path, top_path, child_path, payload_path):
    source = read(tool_path, 241989, TOOL)
    top = read(top_path, 12288, TOP)
    padded_top = sha(top.ljust(65536, b"\0"))
    require(padded_top == "8541a84de20e6e8834e92730fd7c7edd82e9ffb24fbeb2fe1cadfaf7324a74f7",
            "R4.4 physical vbmeta")
    child = read(child_path, 2368, CHILD)
    payload = read(payload_path, N, PAYLOAD)
    require(sha(payload[4096:4096+44763648]) == IMAGE and
            struct.unpack_from("<I", payload, 16)[0] == 0x220001ac, "reviewed kernel and OS field")
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        (w / "avbtool.py").write_bytes(source)
        # Execute the same verified source bytes for the two in-process checks below.
        import types
        avb = types.ModuleType("avbtool")
        avb.__file__ = str(w / "avbtool.py")
        exec(compile(source, avb.__file__, "exec"), avb.__dict__)
        chain, props = references(avb, top, child)
        base = ["add_hash_footer", "--partition_size", str(SIZE), "--partition_name", "boot",
                "--algorithm", "SHA256_RSA4096", "--hash_algorithm", "sha256"]
        cap = int(tool(w, *base, "--calc_max_image_size"))
        require(cap == 100593664 and N <= cap, "payload capacity")
        path = w / "boot.img"
        path.write_bytes(payload)
        subprocess.run(["openssl", "genrsa", "-out", "ephemeral.pem", "4096"], cwd=w,
                       check=True, timeout=90, capture_output=True)
        # Same property lengths, visibly synthetic values. No ROM release identity.
        args = []
        for key, value in props.items():
            label = "REVIEW_ONLY_" if key.endswith("fingerprint") else "X"
            args.extend(["--prop", key + ":" + label.ljust(len(value), "X")])
        tool(w, *base, "--image", "boot.img", "--key", "ephemeral.pem",
             "--rollback_index", str(ROLLBACK), *args)
        verify = ["verify_image", "--image", "boot.img", "--key", "ephemeral.pem"]
        tool(w, *verify)
        require(path.stat().st_size == SIZE, "full slot size")
        with path.open("rb") as f:
            require(f.read(N) == payload, "pre-AVB changed")
            blob = f.read(2368)
            remaining = SIZE - N - len(blob) - 64
            while remaining:
                n = min(remaining, 1048576)
                require(f.read(n) == bytes(n), "padding")
                remaining -= n
            footer = avb.AvbFooter(f.read(64))
        require((footer.original_image_size, footer.vbmeta_offset, footer.vbmeta_size) ==
                (N, N, len(blob)), "footer")
        lab_key, descriptors = signed(avb, blob, 0, ROLLBACK)
        hd, = [d for d in descriptors if isinstance(d, avb.AvbHashDescriptor)]
        require((hd.partition_name, hd.image_size, hd.hash_algorithm, hd.flags) == ("boot", N, "sha256", 0)
                and len(hd.salt) == 32 and sha(hd.salt + payload) == hd.digest.hex(), "coverage")
        require(chain.public_key != lab_key, "lab key separation")
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                avb.Avb().verify_image(str(path), None, None, False, False, expected_key=chain.public_key)
            except avb.AvbError as exc:
                require("does not match key in chained descriptor" in str(exc), "wrong reason")
            else:
                raise ValueError("unexpected chain match")
        # Corrupt only the private temporary copy and require a payload digest rejection.
        with path.open("r+b") as f:
            f.seek(4096)
            f.write(bytes([payload[4096] ^ 1]))
        tool(w, *verify, fail=b"does not match digest in descriptor")
    return dict(status="REVIEW_REQUIRED", boot_allowed=False, release_allowed=False,
                boot_tested=False, flashable=False, device_decision=None, input_sha256=PAYLOAD,
                kernel_sha256=IMAGE, stock_top_sha256=TOP, stock_child_sha256=CHILD,
                stock_boot_chain_key_sha256=CHAIN, stock_chain_location=4, padded_top_sha256=padded_top,
                stock_top_flags=3, boot_flags=0, boot_rollback_index=ROLLBACK,
                header_patch_month="2026-12", stock_boot_property_patch="2026-09-01",
                stock_metadata_signatures=True, avbtool_sha256=TOOL, algorithm="SHA256_RSA4096",
                max_avb_payload=cap, margin=cap-N, payload_bytes=N, covered_bytes=hd.image_size,
                partition_bytes=SIZE, vbmeta_offset=N, vbmeta_bytes=len(blob),
                zero_padding_after_vbmeta=SIZE-N-len(blob)-64, footer_offset=SIZE-64, footer_bytes=64,
                ephemeral_lab_key_verified=True, lab_properties="synthetic, same lengths",
                stock_chain_rejected_lab_key=True, lab_mutation_rejected=True, image_exported=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("tool", "vbmeta", "boot_vbmeta", "pre_avb"):
        cli.add_argument(name, type=Path)
    opt = cli.parse_args()
    print(json.dumps(exercise(opt.tool, opt.vbmeta, opt.boot_vbmeta, opt.pre_avb), indent=2))
