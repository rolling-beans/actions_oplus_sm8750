# VPNHide public-header KMI regression

## Status

**Verified in CI: all 54 historical CRC regressions restored, all 23 new VPNHide
export CRCs preserved, and a full linked Image built.**

[GitHub Actions run 46195224053](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46195224053)
succeeded from build commit
[`6abe581e3e739f7325c58213d5bf5d7297837478`](https://github.com/rolling-beans/actions_oplus_sm8750/commit/6abe581e3e739f7325c58213d5bf5d7297837478).
All 34,353 observed imports in the private 593-module collection match the
candidate. The guard remains `UNVERIFIED` because first-stage `vendor_boot` and
`odm` coverage is incomplete and source coverage has not been approved.

The [patch](../patches/vpnhide-kmi-header.patch) and
[AnyKernel3 artifact](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46195224053/artifacts/15283747860)
are available for review. This work did not flash a device or modify `master`;
boot, runtime module loading, and VPNHide behavior remain untested.

This record distinguishes source inspection, object-level symbol-version evidence,
and validation of the resulting linked kernel. A successful build alone is not a
module-loading or runtime test.

## Problem and fixed inputs

Earlier comparisons between
[parser-off without VPNHide, run 46035925279](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46035925279)
and
[parser-off with VPNHide, run 46039703213](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46039703213)
found **54 changed common export CRCs**, **23 added exports**, and no removed
exports. The expected 54 baseline/original pairs are stored in
[`vpnhide-expected-crcs.json`](../.github/scripts/vpnhide-expected-crcs.json).

The private module-import audit identified six CRC mismatches in four collected
module binaries:

| Module | Required export | Required CRC | Original VPNHide CRC |
|---|---|---|---|
| `vendor/rmnet_sch.ko` | `register_qdisc` | `0xe3472da5` | `0xda2049d2` |
| `vendor/rmnet_sch.ko` | `unregister_qdisc` | `0xa8e4af42` | `0xd16b1f4a` |
| `system_dlkm/8021q.ko` | `generic_hwtstamp_get_lower` | `0x35b07e68` | `0x3d8a971a` |
| `system_dlkm/8021q.ko` | `generic_hwtstamp_set_lower` | `0xd59ad056` | `0x4e231926` |
| `system_dlkm/ieee802154_socket.ko` | `dev_load` | `0xb990ab45` | `0xb0c34851` |
| `system_dlkm/tipc.ko` | `__ip_dev_find` | `0x2ddef6ce` | `0x58e98057` |

These are symbol-version incompatibilities for the collected binaries, not a
measurement of their functional importance or proof of complete firmware coverage.

| Input | Pinned value |
|---|---|
| Kernel source | [`palazik/android_kernel_common_oneplus_sm8750@7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/tree/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b) |
| Kernel source archive SHA256 | `1f810b2f389bf78400cced902f1a360f48922aed104d69b8f698cdef5696e5c6` |
| VPNHide Next 2.5.9 | [`soranerai/vpnhide_next_backend@1d68113b8cf48b0f9252332921c3245bcb75ca8c`](https://github.com/soranerai/vpnhide_next_backend/tree/1d68113b8cf48b0f9252332921c3245bcb75ca8c) |
| Kernel profile | `android15-6.6`, ARM64 |
| Toolchain | AOSP `clang-r563880c`; actual version retained in evidence |
| Relevant configuration | `CONFIG_MODVERSIONS=y`, `CONFIG_VPNHIDE=y`, `CONFIG_BPF_STREAM_PARSER=n` in all three object variants |

Other workflow dependencies are not all pinned. The experiment compares copies
of one fully prepared source tree on the same runner, and requires the historical
54 CRC pairs to reproduce before accepting the candidate.

## Source finding and candidate

The pinned
[`inject_modern.py`](https://github.com/soranerai/vpnhide_next_backend/blob/1d68113b8cf48b0f9252332921c3245bcb75ca8c/kpatch/scripts/inject_modern.py)
and
[`fix_cmsg_hooks.py`](https://github.com/soranerai/vpnhide_next_backend/blob/1d68113b8cf48b0f9252332921c3245bcb75ca8c/kpatch/scripts/fix_cmsg_hooks.py)
insert `linux/vpnhide.h` before existing includes. The
[public header](https://github.com/soranerai/vpnhide_next_backend/blob/1d68113b8cf48b0f9252332921c3245bcb75ca8c/kpatch/include/linux/vpnhide.h)
then brings full networking and BPF definitions into every patched translation
unit. This can change the transitive type graph used by `genksyms`, even when an
existing export's own function signature is untouched. The particular changed
definitions must be established from the experiment's `.symtypes` evidence.

The candidate [public header](../.github/scripts/vpnhide-lean.h):

- Uses forward declarations for pointer-only struct/union parameters.
- Retains `linux/types.h`, `linux/version.h`, and the actual
  [`linux/sockptr.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/include/linux/sockptr.h)
  definition required by the by-value `sockptr_t` parameter.
- Preserves the enabled prototypes and disabled stub bodies; makes the
  `VPNHIDE_*SOCKPTR` macros available to the disabled branch too.
- Preserves `VPNHIDE_SOCK_FROM_FILE_ONE_ARG` and
  `VPNHIDE_FIB_RULE_HAS_UID_RANGE` as detected by upstream `apply.sh`.
- Leaves the injected hooks, backend implementations, and their settings intact.

The final fix also adds `#include <linux/ipv6.h>` to the private
`security/vpnhide/vpnhide.h`, immediately before its public-header include.
This keeps complete IPv6 definitions in the backend without exposing them
through the public header to all 18 kernel translation units.

The candidate adds no `__GENKSYMS__` conditional, CRC override, or replacement
definition of a kernel type. Its remaining `sockptr.h` dependency still includes
memory-management and scheduler headers; the experiment measures the resulting
type graph instead of assuming these dependencies are harmless.

## Experiment

[`kmi_vpnhide_probe.sh`](../.github/scripts/kmi_vpnhide_probe.sh)
snapshots the 18 affected translation units immediately before VPNHide is
applied. It then builds three copies with separate output directories:

| Variant | Hooked source files | Public header | Backend object compilation |
|---|---|---|---|
| `baseline` | Pre-VPNHide snapshot | Unused original header remains in tree | Omitted |
| `original` | Original VPNHide injection | Pinned upstream header, including detected defines | Four objects |
| `lean` | Same injection as `original` | Candidate, including the same detected defines | Same four objects |

All three start from the same resolved `.config`; equality is checked again
after `olddefconfig`. Baseline keeps `CONFIG_VPNHIDE=y` to isolate source/header
changes from configuration changes. It is an object-comparison control, not a
separate bootable baseline kernel.

The 18 translation units cover every modern-injector call site:

```text
kernel/bpf/syscall.c
net/core/dev_ioctl.c          net/core/fib_rules.c
net/core/net-procfs.c         net/core/rtnetlink.c
net/ipv4/fib_semantics.c      net/ipv4/fib_trie.c
net/ipv4/devinet.c            net/ipv4/udp.c
net/ipv4/ip_sockglue.c
net/ipv6/ip6_fib.c            net/ipv6/route.c
net/ipv6/addrconf.c           net/ipv6/udp.c
net/ipv6/af_inet6.c           net/ipv6/datagram.c
net/sched/sch_api.c           net/socket.c
```

The backend objects are `core.o`, `hook_socket.o`, `hook_netlink.o`, and
`hook_fs.o` under `security/vpnhide/`. The candidate header is also compiled as
the only include in separate enabled/disabled smoke translation units.

With `KBUILD_SYMTYPES=1`, the experiment preserves `#SYMVER` records from object
command files and the associated `.symtypes` tables. The
[comparison script](../.github/scripts/kmi_vpnhide_compare.py) requires:

1. Complete required evidence and identical effective configuration.
2. Exact reproduction of all 54 historical baseline/original CRC pairs.
3. Restoration of every baseline export in the compiled set, with no removal.
4. Identical original/lean export sets and unchanged CRCs for all 23 new exports.

The report also records definition differences and shortest type-reference
paths for changed exports. After the comparison succeeds, the workflow selects
the candidate header in the main source tree and builds a full linked
`Image`. Any failed comparison stops that selection and the full build.

## Results

| Check | First probe, run 46194673195 | Final probe, run 46195224053 |
|---|---|---|
| Three-way object builds and effective-config equality | PASS | PASS |
| Export counts | Baseline 233; original 256; lean 256 | Baseline 233; original 256; lean 256 |
| Historical 54 CRC pairs reproduced | PASS, all 54 exact | PASS, all 54 exact |
| Baseline CRCs restored by candidate | PASS, all 233 | PASS, all 233 |
| Saved baseline/lean type tables for exporting kernel TUs | Identical in all 17 | Identical in all 17 |
| New 23 VPNHide export CRCs preserved | FAIL: 19 unchanged, four changed | PASS, all 23 unchanged |
| Saved original/lean type tables for four backend TUs | Two differed | Identical in all four |
| Standalone header compile with VPNHide enabled/disabled | PASS, both forms | PASS, both forms |
| Object acceptance status | `NOT_CONFIRMED`, new-export gate failed | `TARGET_CRC_RESTORED`, all 12 gates PASS |
| Linked Image build and final `vmlinux.symvers` review | Not attempted after failed gate | PASS, 17,439 exports |
| Recheck against private module-import evidence | Not attempted | All 34,353 observed imports match |
| Runtime module loading and VPNHide behavior | NOT TESTED | NOT TESTED |

The [first probe](https://github.com/rolling-beans/actions_oplus_sm8750/actions/runs/46194673195)
was an informative failed gate, not an accepted build. The final
[object comparison](../kmi/vpnhide-20261129/object-comparison.json) records the
complete passing result. The [type-cause summary](../kmi/vpnhide-20261129/type-cause.json)
records the measured type transitions and equality checks.

### Linked kernel and private import audit

The [linked report](../kmi/vpnhide-20261129/linked-report.json) confirms that all
256 object-level export CRCs occur unchanged in the final kernel. The
[full export comparison](../kmi/vpnhide-20261129/export-comparison.json) goes
beyond that target set:

| Reference | Common exports | CRC changes | Other symbol-table field changes | Added / removed |
|---|---:|---:|---:|---|
| Parser-off B, without VPNHide | 17,416 | 0 | 0 | 23 VPNHide exports / 0 |
| Original parser-off D, with VPNHide | 17,439 | Exactly the 54 restorations | 0 | 0 / 0 |

The final `.config` is byte-identical to D2 run 46039703213, checked against a
freshly retrieved artifact 15219004209; its effective selections also have zero
differences. See the [D2 configuration comparison](../kmi/vpnhide-20261129/D2-config-comparison.json).

| Output | SHA256 |
|---|---|
| `Image` | `4136b3b2dfab18585f83974744fead67da77e448f07d0fd0a16ae283bcad04e3` |
| `vmlinux.symvers` | `5ced2cd114f6a1a66347fe1e2ecbf22b3e9722af3560b5b13f86bda63f464b82` |
| `.config` | `574d8d03716bb63946ae177fc0c33f9ddb39f4a28dc95b570acdb282e8cd301f` |

The [aggregate module audit](../kmi/vpnhide-20261129/module-imports.json) covers
593 collected modules and 34,353 required import instances: 29,893 provided by
the kernel and 4,460 by vendor modules. All match. The six earlier CRC mismatches
in four modules are now zero; the guard has no definite-rejection or
potential-risk entries for this collection. It retains `UNVERIFIED` status for
the uncaptured `vendor_boot`/`odm` sources and unapproved source coverage.

The previously catalogued 24 differences from the source STG reference remain
unchanged: every common B export retains its CRC. This fix therefore preserves
that earlier baseline and does not establish that all 24 differences are safe
at the structural or behavioral ABI level.

### Measured cause of the historical 54 changes

The saved `type-differences.json` and per-object `.symtypes` files show that
every changed existing definition in this comparison transitions from
`struct NAME { UNKNOWN }` to its complete definition. There are seven distinct
such types:

- **BPF group:** `bpf_offloaded_map`, `bpf_prog`, `bpf_prog_array`, `bpf_run_ctx`,
  defined in the pinned
  [`linux/bpf.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/include/linux/bpf.h).
- **IPv6/TCP group:** `ipv6_devconf`, `request_sock_ops`, `timewait_sock_ops`.
  The pinned
  [`linux/ipv6.h`](https://github.com/palazik/android_kernel_common_oneplus_sm8750/blob/7c4d3772a8db0a7ba1f010ffe87fa9e5cfbd237b/include/linux/ipv6.h)
  supplies the first definition and includes `linux/tcp.h`; its dependencies
  reach `net/request_sock.h` and `net/timewait_sock.h` for the other two.

| Translation unit | Changed export CRCs | Changed definitions reachable from every affected export |
|---|---:|---|
| `kernel/bpf/syscall.c` | 14 | All three IPv6/TCP types |
| `net/core/dev_ioctl.c` | 3 | All four BPF types |
| `net/core/fib_rules.c` | 9 | All four BPF types |
| `net/ipv4/devinet.c` | 5 | All four BPF types |
| `net/ipv4/ip_sockglue.c` | 9 | All four BPF types |
| `net/sched/sch_api.c` | 14 | All seven types |
| **Total** | **54** | |

Representative exact paths in the saved graph, with `struct` prefixes omitted:

- `register_qdisc → Qdisc_ops → sk_buff → net_device → bpf_prog`.
- `generic_hwtstamp_get_lower → net_device → bpf_prog`.
- `dev_load → net → netns_bpf → bpf_prog_array`.
- `__ip_dev_find → net_device → net_device_ops → netdev_bpf → bpf_offloaded_map`.
- `ip_setsockopt → sock → mem_cgroup → task_struct → bpf_run_ctx`.
- `bpf_prog_put → bpf_prog → bpf_prog_aux → bpf_prog_offload → net_device → rtnl_link_ops → net → netns_ipv6 → ipv6_devconf`.
- `register_qdisc → Qdisc_ops → sk_buff → sock → proto → request_sock_ops`;
  the same prefix also reaches `timewait_sock_ops`.

The public header's additional definitions therefore explain the regression
through actual transitive type references. In the lean variant the saved tables
for all 17 exporting kernel TUs return exactly to baseline, including the
expanded graph, not merely matching CRC values. The eighteenth TU,
`net/core/net-procfs.c`, compiles successfully but has no exports and therefore
no generated `.symtypes` file.

### Why four new VPNHide CRCs changed in the first candidate

Only `security/vpnhide/hook_fs.c` and `hook_netlink.c` have differing common type
definitions between original and lean: `ipv6_devconf` becomes `UNKNOWN`, and
its nested `ipv6_stable_secret` record disappears. This reaches four exports:

| Export | Original CRC | First lean CRC |
|---|---|---|
| `vpnhide_bpf_lookup_batch` | `0x908ac602` | `0x3a15bd08` |
| `vpnhide_bpf_lookup_elem` | `0xfd6e5a39` | `0x9360d0e2` |
| `vpnhide_should_hide_dev` | `0x180f97aa` | `0x1d412043` |
| `vpnhide_skip_fib_rule` | `0x5620e141` | `0x382e1076` |

For example, `vpnhide_skip_fib_rule → fib_rule → net → netns_ipv6 → ipv6_devconf`.
The private-header include restores that backend dependency. The other two
backend TUs already include `net/ipv6.h`, so they already retain the complete
definition. The final probe confirms that all four backend `.symtypes` tables
match the original and that all 23 new export CRCs are preserved.

Evidence includes `report.json`, `report.md`, `type-differences.json`, effective
configs, build logs, copied command/type files, header provenance, and the
applied header diff. Linked-kernel evidence must be considered separately from
the object report, whose `linked_image_built` field describes only its own scope.

## Interpretation limits

Restored CRCs establish symbol-version compatibility for the assessed exports.
They do not establish all structure offsets, all external-module compatibility,
or VPNHide runtime behavior. The private module collection also does not cover
every possible firmware module source.

The saved tables demonstrate the specific `UNKNOWN`-to-defined transitions
listed above. This establishes a cause in the header's visible type graph; it
does not establish that include ordering alone was responsible. The correction
removes unnecessary complete definitions from the public header while retaining
the backend definitions needed for its own API.

This work runs in CI. Device flashing, rebooting, and runtime module loading are
separate operations.

