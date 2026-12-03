#!/bin/sh
# Build the prebuilt mtdstub (arm64, Android API 34) with the Android NDK.
#   ANDROID_NDK_HOME=<ndk> tools/mtdstub/build.sh
# The result is written next to this script as mtdstub and must match mtdstub.sha256 when built with
# the NDK version written there (the vendor step only uses the checked-in binary, it never builds).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ndk=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME to the Android NDK}
host=$(ls "$ndk/toolchains/llvm/prebuilt" | head -n 1)
cc="$ndk/toolchains/llvm/prebuilt/$host/bin/clang"
cd "$here"
"$cc" --target=aarch64-linux-android34 -O2 -Wall -Wextra -Werror \
    -ffile-prefix-map="$here"=. -fno-ident -Wl,--build-id=none -Wl,-z,max-page-size=4096 -s \
    -o mtdstub mtdstub.c -lbinder_ndk -ldl
grep -o 'Pkg.Revision = .*' "$ndk/source.properties"
shasum -a 256 mtdstub 2>/dev/null || sha256sum mtdstub
