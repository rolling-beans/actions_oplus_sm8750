"""R4.12 observation logic with the separately pinned R4.12a context checks."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r412"))
from observe412 import HEADER, OBSERVE, FINISH


def render():
    raw = (HERE / "read412a.sh").read_bytes()
    if sha256(raw).hexdigest() != "515e1c8ec6679eb259404f762fcbc077ef31503a5ada0153bbaaa13eedc83731":
        raise ValueError("unexpected baseline")
    check = raw.decode("ascii")
    # Keep the original ROM, HAL, OTA, manager, ZIP, free space and absence
    # checks, but remove the requirement for old partition contents.
    pre = check[check.index("stop49()"):check.index("# Read the public binding")]
    tail = check[check.index("# Conservative headroom"):].split("printf '%s\\n' 'R412A READ_OK", 1)[0]
    if "state49" not in tail or "READ_OK" in tail:
        raise ValueError("context boundary")
    return HEADER + OBSERVE + pre + tail + FINISH


if __name__ == "__main__":
    print(render(), end="")
