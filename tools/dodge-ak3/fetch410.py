"""Retrieve the #37 OTA range over HTTPS and verify the original init_boot bytes."""
import argparse
from http.client import HTTPException
import lzma
from pathlib import Path
from urllib.request import build_opener, Request

from package410 import b, fetch37, require, sha


def read_init(url):
    start, size, _, expected, *_ = fetch37.PARTS["init_boot"]
    require(expected == b.STOCK_INIT, "stock digest")
    span = f"{start}-{start + size - 1}"
    headers = {"Accept-Encoding": "identity", "Range": "bytes=" + span,
               "User-Agent": "Dodge-R4.10/1.0"}
    with build_opener(fetch37.TLSOnly()).open(Request(url, headers=headers), timeout=40) as r:
        packed = fetch37.receive(r, span, size)
    data = b"".join(fetch37.blocks("init_boot", packed))
    require(len(data) == 8388608 and sha(data) == expected, "init_boot #37")
    return data


def get_init():
    # Different HTTPS mirrors of exactly the same OTA file. Reject different bytes.
    for server in ("downloads", "netix.dl", "pilotfiber.dl", "phoenixnap.dl", "freefr.dl"):
        url = fetch37.URL.replace("downloads.sourceforge.net", server + ".sourceforge.net")
        try:
            return read_init(url)
        except (HTTPException, EOFError, OSError, ValueError, lzma.LZMAError) as err:
            print(f"{server}: {type(err).__name__} {err}", flush=True)
    raise RuntimeError("no verified OTA #37 init_boot range")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    opt = cli.parse_args()
    payload = get_init()
    with opt.out.open("xb") as target:
        target.write(payload)
    print("verified OTA init_boot", len(payload), sha(payload))
