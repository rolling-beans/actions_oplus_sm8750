"""Inspect a Linux dm-snapshot v1 COW buffer. No device I/O and no snapshot changes."""
from hashlib import sha256
from struct import unpack_from


def require(ok, label):
    if not ok:
        raise ValueError(label)


def chunks(data, size):
    require(len(data) >= 16, "short header")
    magic, valid, version, sectors = unpack_from("<4I", data)
    require((magic, valid, version, sectors) == (0x70416e53, 1, 1, 8), "expected valid SnAp v1, 4 KiB")
    page = sectors * 512
    require(not len(data) % page and size > 0 and not size % page, "alignment")
    stride = 1 + page // 16
    count = len(data) // page
    table, used = {}, set()
    for area in range(1, count, stride):
        for i in range(page // 16):
            old, new = unpack_from("<QQ", data, area * page + i * 16)
            if new == 0:
                return table
            require(old < size // page and old not in table, "old chunk")
            require(new < count and new % stride != 1 and new not in used, "new chunk")
            table[old] = new
            used.add(new)
    raise ValueError("no terminator")


def compare(data, original, base=None):
    """Missing exceptions must come from the target's base, never from the expected image."""
    table = chunks(data, len(original))
    page = 4096
    count = len(original) // page
    require(base is None or len(base) == len(original), "base length")
    require(len(table) == count or base is not None, "incomplete without base")
    digest = sha256()
    for old in range(count):
        raw, n = (data, table[old]) if old in table else (base, old)
        block = raw[n*page:(n+1)*page]
        require(block == original[old*page:(old+1)*page], "different chunk")
        digest.update(block)
    return dict(cow_bytes=len(data), chunk_bytes=page, exceptions=len(table),
                from_base=count-len(table), bytes=len(original), sha256=digest.hexdigest())
