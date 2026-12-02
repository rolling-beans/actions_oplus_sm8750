#!/usr/bin/env bash
# Three-way current-main comparison on disposable CI source copies. No device access.
set -euo pipefail
: "${GITHUB_WORKSPACE:?GITHUB_WORKSPACE is required}"
W="$GITHUB_WORKSPACE"
S="$W/kernel_workspace/common"
E="$W/vpnhide-kmi-evidence"
HELPERS="$W/ci-tools/.github/scripts"
PROFILE="${2:?Explicit profile required: v3-b8b73c31}"
[[ "$PROFILE" == v3-b8b73c31 ]] || { echo "Unsupported profile: $PROFILE" >&2; exit 2; }
SOURCES=(
  kernel/bpf/syscall.c
  net/core/dev_ioctl.c
  net/core/fib_rules.c
  net/core/neighbour.c
  net/core/net-procfs.c
  net/core/rtnetlink.c
  net/core/sock.c
  net/ethtool/netlink.c
  net/ipv4/devinet.c
  net/ipv4/fib_semantics.c
  net/ipv4/fib_trie.c
  net/ipv4/ip_sockglue.c
  net/ipv4/route.c
  net/ipv4/udp.c
  net/ipv6/addrconf.c
  net/ipv6/addrlabel.c
  net/ipv6/af_inet6.c
  net/ipv6/datagram.c
  net/ipv6/ip6_fib.c
  net/ipv6/ipv6_sockglue.c
  net/ipv6/route.c
  net/ipv6/udp.c
  net/sched/cls_api.c
  net/sched/sch_api.c
  net/socket.c
)
BACKEND=(security/vpnhide/core.c security/vpnhide/hook_socket.c
         security/vpnhide/hook_netlink.c security/vpnhide/hook_fs.c)
mkdir -p "$E"

if [[ "${1:-}" == snapshot ]]; then
  [[ ! -e "$E/sources/baseline" ]] || { echo 'Baseline snapshot already exists' >&2; exit 1; }
  mkdir -p "$E/sources/baseline"
  cd "$S"
  for src in "${SOURCES[@]}"; do
    test -s "$src"
    if grep -q 'linux/vpnhide.h' "$src"; then
      echo "Baseline already contains VPNHide: $src" >&2; exit 1
    fi
  done
  cp --parents "${SOURCES[@]}" "$E/sources/baseline/"
  sha256sum "${SOURCES[@]}" > "$E/sources-baseline.sha256"
  printf '%s\n' "$PROFILE" > "$E/profile.txt"
  find kernel net -type f -name "*.c" -print0 | sort -z | xargs -0 sha256sum > "$E/all-c-before.sha256"
  exit 0
fi
[[ "${1:-}" == run ]] || { echo 'Usage: kmi_vpnhide_current_probe.sh snapshot|run v3-b8b73c31' >&2; exit 2; }

test -s "$W/kout/.config"
test -s "$W/vpnhide-lean.h"
test -s "$W/vpnhide-lean-private.h"
grep -qx "$PROFILE" "$E/profile.txt"
cp "$W/vpnhide-backend-revision.txt" "$W/kernel-source-revision.txt" "$E/"
test -s "$E/sources/baseline/kernel/bpf/syscall.c"
grep -qx 'CONFIG_VPNHIDE=y' "$W/kout/.config"
grep -qx 'CONFIG_MODVERSIONS=y' "$W/kout/.config"
grep -qx '# CONFIG_BPF_STREAM_PARSER is not set' "$W/kout/.config"
mkdir -p "$E/sources/original"
cd "$S"
find kernel net -type f -name "*.c" -print0 | sort -z | xargs -0 sha256sum > "$E/all-c-after.sha256"
python3 - "$E" "${SOURCES[@]}" <<'PYDELTA'
import json, sys
from pathlib import Path
e = Path(sys.argv[1])
def records(name):
    return {path: h for h, path in (line.split("  ", 1) for line in (e/name).read_text().splitlines())}
before, after = records("all-c-before.sha256"), records("all-c-after.sha256")
assert before.keys() == after.keys(), "existing C-source inventory changed"
changed = sorted(p for p in before if before[p] != after[p])
expected = sorted(sys.argv[2:])
(e/"source-delta.json").write_text(json.dumps({"changed":changed,"expected":expected},indent=2)+"\n")
assert changed == expected, (changed, expected)
PYDELTA
cp --parents "${SOURCES[@]}" "${BACKEND[@]}" include/linux/vpnhide.h \
  security/vpnhide/vpnhide.h "$E/sources/original/"
for src in "${SOURCES[@]}"; do
  [[ "$(grep -c '^#include <linux/vpnhide.h>' "$src")" == 1 ]] || {
    echo "Unexpected VPNHide include count: $src" >&2; exit 1;
  }
done
sha256sum "${SOURCES[@]}" "${BACKEND[@]}" include/linux/vpnhide.h \
  > "$E/sources-original.sha256"
cp "$W/kout/.config" "$E/requested.config"
clang --version > "$E/clang-version.txt"

# Preserve ABI feature detection added by upstream apply.sh to the copied header.
python3 - "$S/include/linux/vpnhide.h" "$W/vpnhide-lean.h" "$E" "$W/vpnhide-lean-private.h" <<'PY'
import difflib, hashlib, json, re, sys
from pathlib import Path
original, candidate = [Path(p).read_text() for p in sys.argv[1:3]]
e = Path(sys.argv[3])
detected = re.findall(r'^#define VPNHIDE_(?:SOCK_FROM_FILE_ONE_ARG|FIB_RULE_HAS_UID_RANGE) 1$', original, re.M)
assert original.count('#ifdef CONFIG_VPNHIDE') == candidate.count('#ifdef CONFIG_VPNHIDE') == 1
candidate = candidate.replace('#ifdef CONFIG_VPNHIDE\n', '#ifdef CONFIG_VPNHIDE\n' + ''.join(x+'\n' for x in detected), 1)
assert '__GENKSYMS__' not in candidate
(e/'candidate.h').write_text(candidate)
(e/'applied-header.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True), fromfile='a/include/linux/vpnhide.h', tofile='b/include/linux/vpnhide.h')))
(e/'header-provenance.json').write_text(json.dumps({'detected_defines':detected, 'original_sha256':hashlib.sha256(original.encode()).hexdigest(), 'candidate_sha256':hashlib.sha256(candidate.encode()).hexdigest()}, indent=2)+'\n')
# The first experiment isolated the four backend-only CRC changes to
# ipv6_devconf becoming opaque. Keep that dependency private to VPNHide.
private_path = e/'sources/original/security/vpnhide/vpnhide.h'
private_original = private_path.read_text()
anchor = '#include <linux/vpnhide.h>\n'
assert private_original.count(anchor) == 1
assert '#include <linux/ipv6.h>' not in private_original
private_candidate = Path(sys.argv[4]).read_text()
assert private_candidate == private_original.replace(anchor, '#include <linux/ipv6.h>\n' + anchor, 1)
(e/'candidate-private.h').write_text(private_candidate)
(e/'applied-private-header.patch').write_text(''.join(difflib.unified_diff(private_original.splitlines(True), private_candidate.splitlines(True), fromfile='a/security/vpnhide/vpnhide.h', tofile='b/security/vpnhide/vpnhide.h')))
PY

flags="-O2 -pipe -Wno-error -Wno-implicit-function-declaration -Wno-implicit-int -Wno-default-const-init-var-unsafe -Wno-format -Wno-unknown-warning-option ${EXTRA_CFLAGS:-} ${MAP:-}"
afdo=()
if grep -qx 'CONFIG_AUTOFDO_CLANG=y' "$W/kout/.config"; then
  test -s "${AUTOFDO_PROFILE:?AutoFDO profile is required}"
  afdo=("CLANG_AUTOFDO_PROFILE=$AUTOFDO_PROFILE")
fi

for label in baseline original lean; do
  srcroot="$W/kernel_workspace/vpnhide-$label-common"
  out="$W/vpnhide-$label-out"
  [[ ! -e "$srcroot" && ! -e "$out" ]] || { echo "Experiment destination exists: $label" >&2; exit 1; }
  mkdir -p "$srcroot" "$out" "$E/$label"
  rsync -a --no-owner --no-group --exclude='/.git/' --exclude='/.config' \
    --exclude='/include/config/' --exclude='/include/generated/' \
    --exclude='/arch/arm64/include/generated/' "$S/" "$srcroot/"
  if [[ "$label" == baseline ]]; then
    for src in "${SOURCES[@]}"; do cp "$E/sources/baseline/$src" "$srcroot/$src"; done
  elif [[ "$label" == lean ]]; then
    cp "$E/candidate.h" "$srcroot/include/linux/vpnhide.h"
    cp "$E/candidate-private.h" "$srcroot/security/vpnhide/vpnhide.h"
  fi
  cp "$W/kout/.config" "$out/.config"
  objects=("${SOURCES[@]/%.c/.o}")
  if [[ "$label" != baseline ]]; then objects+=("${BACKEND[@]/%.c/.o}"); fi
  args=(-C "$srcroot" -j"$(nproc --all)" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1
        CROSS_COMPILE=aarch64-linux-gnu- CC=clang LD="$S/ld-wrapper" HOSTLD="$S/ld-wrapper"
        "${afdo[@]}" KCFLAGS="$flags" KBUILD_SYMTYPES=1)
  (
    timeout 180s make "${args[@]}" olddefconfig
    timeout 300s make "${args[@]}" prepare scripts
    timeout 600s make "${args[@]}" "${objects[@]}"
  ) 2>&1 | tee "$E/$label-build.log"
  cp "$out/.config" "$E/$label/effective.config"
  for obj in "${objects[@]}"; do
    dir="$(dirname "$obj")"
    stem="$(basename "$obj" .o)"
    test -s "$out/$dir/.$stem.o.cmd"
    mkdir -p "$E/$label/$dir"
    cp "$out/$dir/.$stem.o.cmd" "$E/$label/$dir/"
    if [[ -f "$out/$dir/$stem.symtypes" ]]; then
      cp "$out/$dir/$stem.symtypes" "$E/$label/$dir/"
    fi
  done
  if [[ "$label" == lean ]]; then
    # Compile the public header on its own in both enabled and disabled forms.
    printf '#include <linux/vpnhide.h>\n' > "$srcroot/security/vpnhide/kmi_header_enabled.c"
    printf '#undef CONFIG_VPNHIDE\n#include <linux/vpnhide.h>\n' > "$srcroot/security/vpnhide/kmi_header_disabled.c"
    timeout 180s make "${args[@]}" \
      KCFLAGS="$flags -Werror=implicit-function-declaration -Werror=implicit-int" \
      security/vpnhide/kmi_header_enabled.o security/vpnhide/kmi_header_disabled.o \
      2>&1 | tee "$E/header-self-contained.log"
  fi
done

comparison_status=0
python3 "$HELPERS/kmi_vpnhide_v3_compare.py" --evidence "$E" --profile "$PROFILE" \
  || comparison_status=$?
cat "$E/report.md" | tee -a "$GITHUB_STEP_SUMMARY"
if (( comparison_status != 0 )); then
  exit "$comparison_status"
fi

# Only a successful full comparison selects the candidate for the linked build.
cmp -s "$S/include/linux/vpnhide.h" "$E/sources/original/include/linux/vpnhide.h"
cmp -s "$S/security/vpnhide/vpnhide.h" "$E/sources/original/security/vpnhide/vpnhide.h"
cp "$E/candidate.h" "$S/include/linux/vpnhide.h"
cp "$E/candidate-private.h" "$S/security/vpnhide/vpnhide.h"
sha256sum "$S/include/linux/vpnhide.h" "$S/security/vpnhide/vpnhide.h" > "$E/selected-header.sha256"
echo 'VPNHide object comparison passed; selected lean header for full Image build.'
