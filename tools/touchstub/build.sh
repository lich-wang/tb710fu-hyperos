#!/bin/sh
# Build the prebuilt touchstub (arm64, Android API 34) with the Android NDK.
#   ANDROID_NDK_HOME=<ndk> tools/touchstub/build.sh
# The checked-in touchstub was built with NDK $NDK_REVISION below and matches touchstub.sha256; the vendor step
# only uses the checked-in binary, it never builds. Another NDK revision is refused: its output differs.
# A changed touchstub.c gives a new binary: update touchstub.sha256 with it.
set -eu
NDK_REVISION=30.0.16248370
here=$(cd "$(dirname "$0")" && pwd)
ndk=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME to the Android NDK}
rev=$(sed -n 's/^Pkg\.Revision *= *//p' "$ndk/source.properties")
if [ "$rev" != "$NDK_REVISION" ]; then
    echo "NDK $rev: touchstub is built with NDK $NDK_REVISION" >&2
    exit 1
fi
host=$(ls "$ndk/toolchains/llvm/prebuilt" | head -n 1)
cc="$ndk/toolchains/llvm/prebuilt/$host/bin/clang"
cd "$here"
"$cc" --target=aarch64-linux-android34 -O2 -Wall -Wextra -Werror \
    -ffile-prefix-map="$here"=. -fno-ident -Wl,--build-id=none -Wl,-z,max-page-size=4096 -s \
    -o touchstub.new touchstub.c -lbinder_ndk -ldl
mv touchstub.new touchstub
got=$( (shasum -a 256 touchstub 2>/dev/null || sha256sum touchstub) | cut -d' ' -f1)
want=$(cut -d' ' -f1 touchstub.sha256)
if [ "$got" = "$want" ]; then
    echo "touchstub $got: matches touchstub.sha256"
else
    echo "touchstub $got: differs from touchstub.sha256 ($want)" >&2
    exit 1
fi
