#!/usr/bin/env bash
# Host build/package only. This never runs the recorder or touches a phone.
set -euo pipefail

if [[ $# != 3 ]]; then
  echo 'usage: build_powerdiag.sh MODULE_DIR OUTPUT_DIR SOURCE_COMMIT' >&2
  exit 2
fi
POWERDIAG_MODULE=$1
POWERDIAG_OUTPUT=$2
POWERDIAG_REVISION=$3
POWERDIAG_SCRIPTS=$(cd -- "$(dirname -- "$0")" && pwd)
POWERDIAG_SDK=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}
if [[ -z "$POWERDIAG_SDK" ]]; then
  echo 'Android SDK location is required (ANDROID_SDK_ROOT or ANDROID_HOME).' >&2
  exit 1
fi
POWERDIAG_NDK="$POWERDIAG_SDK/ndk/27.2.12479018"
if [[ ! -x "$POWERDIAG_NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android26-clang" ]]; then
  POWERDIAG_SDKMANAGER="$POWERDIAG_SDK/cmdline-tools/latest/bin/sdkmanager"
  if [[ ! -x "$POWERDIAG_SDKMANAGER" ]]; then
    echo 'Official Android SDK sdkmanager is unavailable.' >&2
    exit 1
  fi
  "$POWERDIAG_SDKMANAGER" --sdk_root="$POWERDIAG_SDK" --install 'ndk;27.2.12479018'
fi
python3 "$POWERDIAG_SCRIPTS/build_powerdiag.py" \
  "$POWERDIAG_MODULE/native/powerdiag-recorder.c" "$POWERDIAG_OUTPUT/native" --ndk "$POWERDIAG_NDK"
python3 "$POWERDIAG_SCRIPTS/package_powerdiag.py" \
  "$POWERDIAG_MODULE" "$POWERDIAG_OUTPUT" \
  --recorder "$POWERDIAG_OUTPUT/native/powerdiag-recorder" \
  --build-report "$POWERDIAG_OUTPUT/native/recorder-build.json" \
  --revision "$POWERDIAG_REVISION"
