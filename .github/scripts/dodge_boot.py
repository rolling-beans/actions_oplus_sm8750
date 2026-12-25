"""Read-only checks for the exact crDroid 13.2 #37 Android v4 envelope.

No packing, signing or device access. An unchanged AVB chain is checked
separately from byte layout. Neither result authorizes a boot.
"""
from hashlib import sha256
import json
from pathlib import Path
import stat
from struct import unpack_from
import sys

PAGE = 4096
MAX_METADATA = 65536 + PAGE  # avbtool add_hash_footer reserves both areas
BOOT_SIZE = 100663296
BOOT_KERNEL = 36608512
HEADER = "980318c47e5c9f8718c28f1f2f498c860b1ccf87ec8fc6d9d594ce26e429f89f"
BOOT_KEY = "7728e30f50bfa5cea165f473175a08803f6a8346642b5aa10913e9d9e6defef6"
STOCK_VBMETA = "9337bb26552aa731841ade1310815da3e0c62150f960e9828529988cc635a2c8"
ORIGINALS = "987f71d479a9ec5b922f38f912837760a1e7e22980d6ba76f2257e399760c489"


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(raw):
    return sha256(raw).hexdigest()


def regular(path, size):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_size == size, "regular file and length: " + path.name)
    raw = path.read_bytes()
    need(len(raw) == size, "short read")
    return raw


def plan(length):
    end = PAGE + ((length + PAGE - 1) // PAGE) * PAGE
    room = BOOT_SIZE - MAX_METADATA - end
    need(length > 0 and room >= 0, "boot capacity")
    return dict(header_version=4, kernel_offset=PAGE, kernel_bytes=length, ramdisk_bytes=0,
                signature_size=0, avb_original_bytes=end, reserved_bytes=MAX_METADATA,
                remaining_bytes=room, partition_bytes=BOOT_SIZE)


def arm64(image):
    need(len(image) >= 1 << 20 and image[:2] == b"MZ" and image[56:60] == b"ARM\x64",
         "raw EFI arm64 Image")
    offset, memory, flags = unpack_from("<3Q", image, 8)
    need(offset == 0 and memory >= len(image) and flags & 7 == 2, "arm64 LE 4K header")
    return dict(bytes=len(image), sha256=digest(image), memory_bytes=memory, flags=flags)


def payload(raw, image):
    layout = plan(len(image))
    end = layout["avb_original_bytes"]
    need(len(raw) == BOOT_SIZE and raw[:8] == b"ANDROID!", "boot partition")
    need(unpack_from("<I", raw, 8)[0] == len(image), "kernel_size")
    # Normalize only the kernel length, preserving the original OS field,
    # reserved bytes, empty cmdline, header version and signature size.
    header = raw[:8] + BOOT_KERNEL.to_bytes(4, "little") + raw[12:PAGE]
    need(digest(header) == HEADER, "changed v4 header, cmdline or ramdisk")
    need(memoryview(raw)[PAGE:PAGE+len(image)] == image, "packaged Image")
    need(not any(raw[PAGE+len(image):end]), "nonzero kernel padding")
    return layout


def envelope(raw, end):
    magic, major, minor, original, off, size, reserved = unpack_from(">4sIIQQQ28s", raw, -64)
    need((magic, major, minor, original, off, size) ==
         (b"AVBf", 1, 0, end, end, 2368) and not any(reserved), "AVB footer")
    need(off + size <= len(raw)-PAGE and not any(memoryview(raw)[off+size:-64]), "AVB padding")
    return raw[off:off+size]


def verify_avb(raw, layout, stock):
    """Match the pinned #37 chained key and descriptor layout, then verify its signature."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding, rsa

    need(digest(stock) == STOCK_VBMETA, "unverified #37 boot vbmeta")
    end = layout["avb_original_bytes"]
    v = envelope(raw, end)
    # #37 SHA256_RSA4096. Preserve header including rollback_index and flags,
    # all property descriptors, public key and aux padding. The boot hash
    # descriptor may differ only in image_size, salt and digest.
    need(v[:256] == stock[:256] and v[:4] == b"AVB0", "boot AVB header")
    auth, aux = v[256:832], v[832:]
    orig = stock[832:]
    need(aux[:16] == orig[:16] and aux[24:136] == orig[24:136] and aux[200:] == orig[200:],
         "changed AVB descriptors or key")
    need(unpack_from(">3Q", aux) == (2, 184, end) and aux[132:136] == b"boot", "boot hash length")
    need(sha256(aux[136:168] + raw[:end]).digest() == aux[168:200], "stale AVB boot hash")
    key = aux[496:1528]
    need(digest(key) == BOOT_KEY, "ROM chain key")
    signed = v[:256] + aux
    need(sha256(signed).digest() == auth[:32] and not any(auth[544:]), "AVB authentication data")
    public = rsa.RSAPublicNumbers(65537, int.from_bytes(key[8:520], "big")).public_key()
    public.verify(auth[32:544], signed, padding.PKCS1v15(), hashes.SHA256())
    return dict(vbmeta_sha256=digest(v), key_sha256=BOOT_KEY, signature_verified=True,
                loader_trust=None, boot_allowed=False)


def check_pair(folder, candidate=None, image=None):
    """Only read full regular files outside the phone. Always require a clean init_boot."""
    prior = Path(__file__).resolve().parents[2] / "docs/research/dodge-6.6.164/evidence/r4/r41"
    sys.path.insert(0, str(prior))
    import recovery
    data = (prior / "originals.json").read_bytes()
    need(digest(data) == ORIGINALS, "R4.1 inventory")
    refs = {n: v for n, v in json.loads(data).items() if n in ("boot", "init_boot")}
    pair = recovery.verify(folder, refs)
    need(pair == refs and not pair["init_boot"]["modules"], "originals or ramdisk")
    boot = regular(folder / "boot.img", BOOT_SIZE)
    need(digest(boot) == pair["boot"]["sha256"], "stock boot changed")
    kernel = boot[PAGE:PAGE+BOOT_KERNEL]
    layout = payload(boot, kernel)
    avb = envelope(boot, layout["avb_original_bytes"])
    result = dict(originals=pair, kernel=arm64(kernel), layout=layout,
                  stock_avb=verify_avb(boot, layout, avb), candidate=None,
                  release_allowed=False, boot_allowed=False, boot_tested=False)
    if candidate is not None:
        need(image is not None, "verified raw Image required")
        raw = regular(candidate, BOOT_SIZE)
        packed = payload(raw, image)
        result["candidate"] = dict(sha256=digest(raw), kernel=arm64(image), layout=packed,
                                   avb=verify_avb(raw, packed, avb))
    return result


if __name__ == "__main__":
    print(json.dumps(check_pair(Path(sys.argv[1])), indent=2, sort_keys=True))
