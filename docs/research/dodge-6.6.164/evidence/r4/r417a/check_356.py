#!/usr/bin/env python3
"""Replay review-only run 356 from the two unmodified GitHub archives. No device I/O."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[5] / ".github/scripts"))
sys.path.insert(0, str(HERE.parent / "r42a"))
import dodge_r42 as gate
from image_identity import fingerprint, digest, need

HEAD = "ab4e50a59b400cd4bb7dc1f5d001326643eecd57"
RUN = "52453808860"
PREFIX = "home/runner/work/actions_oplus_sm8750/actions_oplus_sm8750/"


def extract(path, receipt, root):
    data = path.read_bytes()
    need(len(data) == receipt["size_in_bytes"] and "sha256:" + digest(data) == receipt["digest"],
         "archive identity: " + receipt["name"])
    root.mkdir()
    with zipfile.ZipFile(BytesIO(data)) as archive:
        for item in archive.infolist():
            name = item.filename.removeprefix(PREFIX)
            need(not item.is_dir() and not set(name.split("/")) & {"", ".", ".."}, "unsafe path")
            target = root / name
            need(target.resolve().is_relative_to(root.resolve()) and not target.exists(), "member")
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                out.write(archive.read(item))  # includes the CRC check
        return len(archive.infolist())


def counts(result):
    return {k: len(v) if isinstance(v, list) else v for k, v in result.items()}


def inspect(diag, review):
    who = gate.identity(HEAD, RUN, "1")
    report = gate.verify(diag, review, who, r417=True)
    evidence = diag / "production-evidence"
    need((review / "review.json").read_bytes() == (evidence / "r42-review.json").read_bytes(),
         "review bytes differ")
    raw = (review / "Image").read_bytes()
    identity = fingerprint(raw, diag, report)
    old = gate.load(HERE.parent / "r42a/identity.json")
    need(identity["notes"]["gnu_build_id"] != old["notes"]["gnu_build_id"], "same build ID as 354")
    need(identity["ikconfig"]["raw"] == old["ikconfig"]["raw"], "IKCONFIG drift vs 354")
    dyn = gate.load(evidence / "dependency-versions-final.json")["dynamic"]
    versions = {"bakasu": "v35354-177b0144-dirty@palaziks", "nomount": "24 (900)"}
    offsets = {}
    for key, value in versions.items():
        literal = value.encode() + b"\0"
        need(raw.count(literal) == 1, "version in Image: " + key)
        offsets[key] = raw.index(literal)
    need(not any(s in raw for s in (b"24 (877)\0", b"v35337-07ca95c7")), "old version")
    modinfo = (diag / "kout/modules.builtin.modinfo").read_bytes().split(b"\0")
    need([v for v in modinfo if v.startswith(b"nomount.version=")] == [b"nomount.version=24 (900)"],
         "NoMount modinfo")
    reference = gate.refresh.reference()
    verified = report["evidence_sha256"]
    need(len(verified) == 34 and all(verified[k] == reference["extra_hashes"][k]
                                    for k in gate.FIXED), "fixed evidence")
    kmi = gate.load(evidence / "kmi-13.2.json")["cases"]
    rom = {key: counts(case) for key, case in kmi.items()}
    policy = gate.load(evidence / "zram-provider.json")
    need(rom == reference["rom_13_2"] and policy["if_both_denied"] == reference["if_both_denied"],
         "module sets")
    link = gate.load(evidence / "linked-report.json")
    exports = len((diag / "kout/vmlinux.symvers").read_bytes().splitlines())
    need(exports == link["actual_exports"] == 17555, "export count")
    return dict(identity=identity, profile=report["profile"], status=report["status"],
                scope={k: report[k] for k in ("boot_allowed", "boot_tested", "packaged",
                                              "release_allowed", "runtime_provider",
                                              "runtime_writeback", "runtime_swap")},
                review_sha256=digest((review / "review.json").read_bytes()),
                fixed_same_as_355=len(gate.FIXED), bound=len(verified),
                strict_total=len(link["checks"]), strict_failed=report["strict_failed"],
                versions=versions, offsets=offsets,
                commits={key: row["commit"] for key, row in dyn.items()},
                inputs=gate.load(evidence / "selection.json")["inputs"],
                prepared=gate.load(evidence / "prepared-manifest.json"),
                exports=exports, rom=rom, if_both_denied=counts(policy["if_both_denied"]),
                size_delta_354=len(raw) - old["bounds"]["file_bytes"],
                remaining_planned_bytes=report["planned_layout"]["remaining_bytes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diagnostics", type=Path)
    parser.add_argument("review", type=Path)
    args = parser.parse_args()
    receipt = gate.load(HERE / "run.json")
    run = receipt["run"]
    need((str(run["id"]), run["head_sha"], run["run_number"], run["run_attempt"]) ==
         (RUN, HEAD, 356, 1), "run identity")
    with tempfile.TemporaryDirectory() as temp:
        diag, review = Path(temp) / "diag", Path(temp) / "review"
        members = {key: extract(path, receipt["artifacts"][key], root)
                   for key, path, root in (("diagnostics", args.diagnostics, diag),
                                           ("review", args.review, review))}
        result = dict(inspect(diag, review), members=members)
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
