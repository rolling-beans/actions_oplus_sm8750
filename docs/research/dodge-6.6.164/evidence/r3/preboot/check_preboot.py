#!/usr/bin/env python3
"""Replay R3.2 from retained records. No device, network, boot or image extraction."""
import csv
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "350"
MODULES = HERE.parents[1] / "modules"
PAIR = {"zram", "zsmalloc"}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(name, folder=HERE):
    return json.loads((folder / (name + ".json")).read_bytes())


def lines_digest(lines):
    return sha256("".join(s + "\n" for s in lines).encode()).hexdigest()


def norm(name):
    return name.removesuffix(".ko").replace("-", "_")


def inventory(name, expected):
    with lzma.open(MODULES / (name + ".tsv.xz"), "rt") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    data = {norm(x["file"]): x for x in rows}
    require(len(data) == len(rows) == expected, name)
    return data


def closure(seed, graph):
    names = set(seed)
    while True:
        other = names.union(*(graph[n] for n in names))
        if other == names:
            return names
        names = other


def sources(ota, boot):
    avb, proofs = read("avb"), read("verity")
    parts = ota["partitions"]
    require(ota["payload_metadata_sha256"] ==
            "fb34ee56348b0de9edd214e50197b7be6403ea171788b870e5f8ce9ebe2f2989", "payload")
    full = {k for k, v in parts.items() if v["complete"] and v["checked"] == v["operations"]}
    require(full == set(boot) | {"vbmeta", "vbmeta_system", "vbmeta_vendor",
                                "system_dlkm", "vendor_dlkm"}, "full images")
    for n in boot:
        require(parts[n]["sha256"] == boot[n]["sha256"], n)
        require(avb["vbmeta" if n == "init_boot" else n]["hashes"][n]["verified_original"], n)
    require(len(avb) == 6 and avb["vbmeta"]["flags"] == 3, "original vbmeta")
    trees = {}
    for n, a in avb.items():
        require(a["signature_self_consistent"] and not a["cmdlines"], n)
        if n != "vbmeta":
            require(avb["vbmeta"]["chains"][n]["key_sha256"] == a["key_sha256"], n)
        if n.startswith("vbmeta"):
            require(parts[n]["sha256"] == a["sha256"], n)
        trees.update(a["trees"])
    require(set(trees) == set(proofs) and len(trees) == 7, "hashtree count")
    for n, p in proofs.items():
        require(p["matched_root"] and p["full"] == (n in full) and
                p["all_data_blocks"] * 4096 == trees[n]["size"], n)
        if n in full:
            require(p["veritysetup_exit"] == 0 and p["data_blocks"] == p["all_data_blocks"], n)
        else:
            require(len(set(parts[n]["checked_indices"])) == parts[n]["checked"] and
                    p["data_blocks"] == 512 * parts[n]["checked"] < p["all_data_blocks"], n)
    for n, f in ota["selected"].items():
        part = n.split(":")[0]
        require(set(f["operations"]) <= set(parts[part]["checked_indices"]), n)
    require(sum(v["data_blocks"] for v in proofs.values() if not v["full"]) == 24064,
            "partial coverage")
    require([sum(p["counts"][suffix] for p in ota["scan"].values())
             for suffix in (".rc", ".sh", ".prop")] == [221, 21, 7], "scan")
    require(boot["vendor_boot"]["fstab"]["system/etc/fstab.default"] ==
            ota["selected"]["vendor:/etc/fstab.default"]["sha256"], "fstab")


def arguments(boot, review):
    cmd = read("cmdline")
    cfg = lzma.decompress((RUN / "kernel.config.xz").read_bytes()).decode().splitlines()
    for line in ['CONFIG_CMDLINE="' + cmd["cmdline"] + '"', 'CONFIG_CMDLINE_EXTEND=y',
                 'CONFIG_SWAP=y', 'CONFIG_ZRAM=y', 'CONFIG_ZSMALLOC=y', 'CONFIG_HZ=250',
                 'CONFIG_ZRAM_MULTI_COMP=y', 'CONFIG_ZSMALLOC_CHAIN_SIZE=8',
                 'CONFIG_ZRAM_DEF_COMP="lzo-rle"', '# CONFIG_ZRAM_WRITEBACK is not set',
                 'CONFIG_MODULE_SIG_PROTECT=y', '# CONFIG_MODULE_SIG_FORCE is not set',
                 'CONFIG_SYSTEM_TRUSTED_KEYS=""', 'CONFIG_CRYPTO_LZ4=y',
                 'CONFIG_CRYPTO_LZ4K=y', 'CONFIG_CRYPTO_LZ4KD=y']:
        require(cfg.count(line) == 1, line)
    require(not any(x.startswith("CONFIG_ZRAM_WRITEBACK=") for x in cfg), "writeback")
    v = boot["vendor_boot"]
    require(boot["boot"]["cmdline"] == boot["init_boot"]["cmdline"] == "" and
            not boot["init_boot"]["modules"] and not v["pair"] and v["modules"] == 399, "ramdisk")
    require(len(v["bootconfig"]) == 232 and all(s.startswith("androidboot.") for s in
            v["bootconfig"].splitlines()) and len(v["cmdline"]) == cmd["header_bytes"] == 152,
            "vendor bootconfig")
    require(len(boot["dtbo"]["trees"]) == 6 and all(not any(t[k] for k in
            ("matches", "args", "chosen_targets")) for t in boot["dtbo"]["trees"]), "overlays")
    lengths = []
    for tree in v["trees"]:
        key = tree["chosen_bootargs_sha256"]
        args = v["arguments"][key]
        require(sha256(args.encode()).hexdigest() == key and not tree["matches"], key)
        for a, b in ((args, v["cmdline"]), (v["cmdline"], args)):
            text = " ".join((cmd["cmdline"], a, b))
            require(re.findall(r"(?:^| )module[_-]blacklist=(\S*)", text) == ["zram,zsmalloc"]
                    and " -- " not in text and len(text.encode()) < 2048, "static arguments")
            lengths.append(len(text.encode()))
    require(len(lengths) == cmd["model_both_denied"] == cmd["cases"] == 26 and
            sorted(set(lengths)) == cmd["merged_lengths"] == [780, 808, 877], "DT pairs")
    controls = cmd["controls"]
    require(len(controls) == 15 and controls["later_dt_param"]["unrelated"] == -1 and
            controls["later_dt_dash_spelling"]["zram"] == 0 and all(
                controls[n][m] == 0 for n in ("dt_empty_value", "prepopulated_buffer",
                                              "missing_chosen", "later_dt_param") for m in PAIR),
            "counterexamples")
    a = review["observed_dec_25"]
    require(a["compiled_bytes"] + 1 + a["chosen_bytes"] == a["cmdline_bytes"] and
            len(cmd["cmdline"]) + 1 + a["chosen_bytes"] == cmd["extra"]["observed_a_length"]
            == 1536 and cmd["extra"]["limit"] == cmd["extra"]["over"] == 2047, "capacity")


def graph_check(ota, boot, review):
    model = review["model"]
    dl = inventory("dlkm", 593)
    early = inventory("early", 399)
    normal = {k for k, m in early.items() if m["closure_normal"] == "1"}
    require(len(normal) == 125 and sum(bool(v["order_normal"]) for v in early.values()) == 123
            and not PAIR.intersection(early), "first stage")
    for k, row in early.items():
        require(row["sha256"] == dl[k]["sha256"], k)
    for part in ("system_dlkm", "vendor_dlkm", "vendor_boot"):
        for path in (MODULES / part).glob("modules.*"):
            expect = (boot[part]["indices"]["lib/modules/" + path.name] if part == "vendor_boot"
                      else ota["dlkm"][part]["indexes"][path.name]["sha256"])
            require(sha256(path.read_bytes()).hexdigest() == expect, str(path))
    cms = read("cms")
    system = {k for k, m in dl.items() if m["partition"] == "system_dlkm"}
    require(cms["files"] == {dl[k]["file"]: dl[k]["sha256"] for k in system}
            and len(system) == cms["verified"] == 95 and cms["unsigned"] == 498 and
            cms["properties"]["zram.ko"]["depends"] == "zsmalloc", "stock CMS inventory")
    for part, count in (("system_dlkm", 1296), ("vendor_dlkm", 3025)):
        data = ota["dlkm"][part]
        names = sorted(m["file"] for m in dl.values() if m["partition"] == part)
        require(data["sorted"] and lines_digest(names) == data["order_sha256"]
                and data["alias_count"] == count and not any(data["aliases_matching_requests"].values()),
                part)
    gki = sorted(dl[k]["file"] for k in system - set(map(norm, model["system_exclusions"])))
    require(len(gki) == 90 and gki[0] == "6lowpan.ko" and gki[-2:] == ["zram.ko", "zsmalloc.ko"]
            and [dl[n]["order_in_partition"] for n in ("zram", "zsmalloc", "6lowpan")]
            == ["2", "43", "44"], "request order")
    snap = review["observed_dec_25"]
    require(snap["observed_system_order"] == ota["dlkm"]["system_dlkm"]["order_sha256"]
            and system - set(snap["absent_system_names"]) == set(map(norm, gki)) - PAIR
            and snap["system_present_by_name"] == len(gki) - 2
            and all(dl[k]["sha256"] != h for k, h in snap["active_hashes"].items()),
            "13.1 vs 13.2 controls")
    graph = {k: set(v["modules.dep"].split(",")) - {""} for k, v in dl.items()}
    require(not graph["6lowpan"] and graph["zram"] == {"zsmalloc"} and
            {k for k, deps in graph.items() if deps & PAIR} == {"zram"}, "pair")
    require(len(graph["msm_sysstats"]) == 9 and graph["msm_sysstats"] <= normal, "first deps")
    direct = [norm(x["file"]) for x in sorted((v for v in dl.values() if v["partition"] ==
              "vendor_dlkm" and v["order_in_partition"] and v["blocklist"] == "0"),
              key=lambda v: int(v["order_in_partition"]))]
    require(len(direct) == 360 and direct[0] == "msm_sysstats" and
            lines_digest(direct) == read("vendor-loader")["audioreach"]["direct_hash"], "vendor")
    hard = closure(direct, graph)
    for line in (MODULES / "vendor_dlkm/modules.softdep").read_text().splitlines():
        t = line.split()
        if t and t[0] == "softdep" and norm(t[1]) in graph:
            graph[norm(t[1])].update(norm(n) for n in t[3:] if norm(n) in graph)
    calls = closure(direct, graph)
    require(len(hard) == 412 and len(calls) == 419 and calls & system == {"libarc4", "rfkill"}
            and calls - hard == set(model["additional"]) <= normal and not calls & PAIR
            and lines_digest(sorted(calls)) == model["vendor_calls_sha256"], "closure")


def models(ota, model):
    a, b = read("gki-loader"), read("vendor-loader")
    require(len(a) == 12 and len(b) == 7, "models")
    x = a["both_blocked"]
    require(x["requests"] == 90 and x["exit"] == 0 and set(x["individual_failures"]) == PAIR
            and x["pair_calls"] == {"zsmalloc": 2, "zram": 0}
            and all(x["pair_detail"][m]["calls"] == [["zsmalloc", 1]] for m in PAIR), "EPERM")
    for name in ("first_signature_rejected", "first_zram", "first_zsmalloc", "first_other_failure"):
        require(a[name]["requests"] == 1 and a[name]["exit"] == 1, name)
    require(a["other_signature_rejected"]["exit"] == 0 and
            "rfcomm" in a["other_signature_rejected"]["individual_failures"], "background")
    for what, path in (("vendor_modules_link", "lib/modules"), ("modprobe_link", "bin/modprobe"),
                       ("find_link", "bin/find")):
        require(sha256(model[what].encode()).hexdigest() ==
                ota["selected"]["vendor:/" + path]["sha256"], path)
    for n in ("first_fail", "dependency_failure"):
        require(b[n]["requests"] == 2 and b[n]["exit"] == 1 and not b[n]["ready"], n)
    require(b["transient"]["requests"] == 361 and b["transient"]["ready"] and
            b["audioreach"] == b["legacy"] == b["already_present"] and
            b["background_fault"]["ready"] and b["background_fault"]["errors"] and
            all(not m["pair"] for m in b.values()), "vendor controls")
    sel = read("selinux")
    files = ota["selected"]
    for part, prefix in (("system:/system", "plat"), ("system_ext:", "system_ext"),
                         ("product:", "product")):
        filename = prefix + "_sepolicy_and_mapping.sha256"
        require(files[part + "/etc/selinux/" + filename]["sha256"] ==
                files[sel["policy"] + "." + filename]["sha256"], filename)
    av = sel["allowed"]
    require(len(av) == 33 and set(av.values()) == {0, 1}, "AV decisions")
    for label in ("system_dlkm_file", "vendor_file"):
        key = "u:r:vendor_modprobe:s0 u:object_r:" + label + ":s0 "
        require(av[key + "system module_load"] and not av[key + "file write"], label)
    require(av["u:r:vendor_modprobe:s0 u:object_r:vendor_modprobe_prop:s0 property_service set"]
            and not av["u:r:vendor_modprobe:s0 u:r:vendor_modprobe:s0 system module_load"], "SELinux")


def main():
    review, ota, boot = read("review"), read("ota"), read("boot")
    provider = read("reports", RUN)["zram-provider.json"]
    run = read("ci", RUN)["run"]
    require(run["head_sha"] == review["head_sha"] and run["id"] == review["run"]
            and run["conclusion"] == "failure" and provider["rom_37_zram_writeback"] == "y"
            and len(provider["raw_overlap"]) == 11 and provider["if_both_denied"]["n"] == 591
            and not review["boot_tested"] and review["stock_key_trusted_by_350"] is None, "scope")
    for record in (review, provider):
        require(record["status"] == "REVIEW_REQUIRED" and record["release_allowed"] is False
                and record["runtime_provider"] is None and record["runtime_writeback"] is None,
                "no inference of runtime status")
    sources(ota, boot)
    arguments(boot, review)
    graph_check(ota, boot, review)
    models(ota, review["model"])
    print("R3.2 replay OK | 26 DT combinations | 593 DLKM, 399 early | 360 -> 412 -> 419")
    print("REVIEW_REQUIRED | release_allowed=false | runtime and boot remain unverified")


if __name__ == "__main__":
    main()
