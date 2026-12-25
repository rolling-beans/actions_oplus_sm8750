"""Exercise Google's pinned Linux client against an in-memory FB01 sink only.
No USB transport, real endpoint, package generation or arbitrary commands.
"""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import struct
import subprocess
import tempfile

BIN = "bfe2ee0bf34a5d885c592eee573963ba955ca096d0c126f15de6651e9ade0d3b"
STOCK = {
    "boot_b": (100663296, "d7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e"),
    "init_boot_b": (8388608, "8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07"),
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def file_digest(path):
    require(path.is_file() and not path.is_symlink(), "regular file only")
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def exact(sock, size):
    raw = bytearray()
    while len(raw) < size:
        block = sock.recv(size - len(raw))
        if not block:
            raise EOFError(len(raw))
        raw.extend(block)
    return bytes(raw)


def respond(sock, data):
    sock.sendall(struct.pack(">Q", len(data)) + data)


def serve(conn, part, case):
    size, digest = STOCK[part]
    base = part[:-2]
    variables = {
        "is-userspace": "no", "slot-count": "2", "current-slot": "b",
        "has-slot:" + base: "yes", "has-slot:" + part: "yes" if case == "double" else "no",
        "is-logical:" + part: "no", "partition-size:" + part: hex(size),
        "partition-type:" + part: "raw", "max-download-size": "0x10000000",
        "snapshot-update-status": "none", "unlocked": "yes", "product": "sun",
    }
    conn.settimeout(10)
    conn.sendall(b"FB01")
    require(exact(conn, 4) == b"FB01", "handshake")
    trace, total, pending, result = [], 0, 0, hashlib.sha256()
    for _ in range(512):
        try:
            n, = struct.unpack(">Q", exact(conn, 8))
        except EOFError as end:
            require(end.args == (0,), "short frame")
            break
        if pending:
            require(0 < n <= pending, "data frame size")
            while n:
                chunk = exact(conn, min(65536, n))
                result.update(chunk)
                n -= len(chunk)
                pending -= len(chunk)
                total += len(chunk)
            if not pending:
                require(total == size and result.hexdigest() == digest, "changed bytes")
                respond(conn, b"OKAY")
            continue
        require(0 < n <= 256, "command size")
        cmd = exact(conn, n).decode("ascii")
        trace.append(cmd)
        if cmd.startswith("getvar:"):
            value = variables.get(cmd[7:])
            if case == "unknown-base" and cmd == "getvar:has-slot:" + base:
                value = None
            respond(conn, b"FAILunknown" if value is None else b"OKAY" + value.encode())
        elif cmd.startswith("download:"):
            require(total == 0 and int(cmd[9:], 16) == size, "unexpected download")
            if case == "deny-download":
                respond(conn, b"FAILsimulated download refusal")
            else:
                pending = size
                respond(conn, ("DATA%08x" % size).encode())
        elif cmd.startswith("flash:"):
            require(total == size and not pending, "premature flash")
            # The sink never writes the payload anywhere, including in success cases.
            ok = cmd == "flash:" + part and case != "deny-flash"
            respond(conn, b"OKAY" if ok else b"FAILsimulated target rejection")
        else:
            raise ValueError("unexpected command " + cmd)
    else:
        raise ValueError("frame limit")
    require(pending == 0 and total in (0, size), "partial transfer")
    return dict(commands=trace, bytes=total, sha256=result.hexdigest() if total else None)


def run(binary, images, part, case):
    with tempfile.TemporaryDirectory() as work, socket.socket() as srv:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        srv.settimeout(8)
        client = [str(binary), "-s", "tcp:127.0.0.1:" + str(srv.getsockname()[1])]
        image = images / (part[:-2] + ".img")
        args = (["--slot=b", "flash", part[:-2]] if case in ("slot", "unknown-base")
                else ["flash", part])
        proc = subprocess.Popen(client + args + [str(image)], cwd=work, env={"HOME": work},
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        try:
            conn, peer = srv.accept()
            with conn:
                require(peer[0] == "127.0.0.1", "not loopback")
                data = serve(conn, part, case)
            output = proc.communicate(timeout=8)[0]
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        cmds = data["commands"]
        targets = [c[6:] for c in cmds if c.startswith("flash:")]
        target = {"double": part + "_b", "unknown-base": part[:-2]}.get(case, part)
        want = [] if case == "deny-download" else [target]
        require(targets == want and (proc.returncode == 0) == (case in ("direct", "slot")),
                (cmds, proc.returncode, output[-320:]))
        require(sum(c.startswith("download:") for c in cmds) == 1, cmds)
        return dict(case=case, part=part, exit_code=proc.returncode, **data)


def exercise(binary, images):
    require(file_digest(binary) == BIN, "wrong executable")
    for p, expected in STOCK.items():
        path = images / (p[:-2] + ".img")
        require((path.stat().st_size, file_digest(path)) == expected, "wrong ROM " + p)
    trials = [run(binary, images, p, case) for p in ("init_boot_b", "boot_b")
              for case in ("direct", "slot", "deny-download", "deny-flash", "double", "unknown-base")]
    return dict(transport="FB01 on 127.0.0.1, SHA-256 sink only", linux_fastboot_sha256=BIN,
                client="35.0.2-12147458", usb=False, windows_executed=False, flash_performed=False,
                max_download_size_simulated=268435456, trials=trials)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("binary", type=Path)
    cli.add_argument("stock_folder", type=Path)
    args = cli.parse_args()
    print(json.dumps(exercise(args.binary.absolute(), args.stock_folder.absolute()), indent=2))
