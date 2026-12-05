#!/bin/sh
# Build the prebuilt mtdstub (arm64, Android API 34) with the Android NDK.
#   ANDROID_NDK_HOME=<ndk> tools/mtdstub/build.sh
# The checked-in mtdstub was built with NDK $NDK_REVISION below and matches mtdstub.sha256; the vendor step
# only uses the checked-in binary, it never builds. Another NDK revision is refused: its output differs.
# A changed mtdstub.c gives a new binary: update mtdstub.sha256 with it.
set -eu
NDK_REVISION=30.0.16248370
here=$(cd "$(dirname "$0")" && pwd)
ndk=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME to the Android NDK}
rev=$(sed -n 's/^Pkg\.Revision *= *//p' "$ndk/source.properties")
if [ "$rev" != "$NDK_REVISION" ]; then
    echo "NDK $rev: mtdstub is built with NDK $NDK_REVISION" >&2
    exit 1
fi
host=$(ls "$ndk/toolchains/llvm/prebuilt" | head -n 1)
cc="$ndk/toolchains/llvm/prebuilt/$host/bin/clang"
cd "$here"
"$cc" --target=aarch64-linux-android34 -O2 -Wall -Wextra -Werror \
    -ffile-prefix-map="$here"=. -fno-ident -Wl,--build-id=none -Wl,-z,max-page-size=4096 -s \
    -o mtdstub.new mtdstub.c -lbinder_ndk -ldl
# Check the new binary before it replaces the checked-in one: a mismatch keeps mtdstub and leaves mtdstub.new.
got=$( (shasum -a 256 mtdstub.new 2>/dev/null || sha256sum mtdstub.new) | cut -d' ' -f1)
want=$(cut -d' ' -f1 mtdstub.sha256)
if [ "$got" != "$want" ]; then
    echo "mtdstub.new $got: differs from mtdstub.sha256 ($want); mtdstub kept" >&2
    exit 1
fi
mv mtdstub.new mtdstub
echo "mtdstub $got: matches mtdstub.sha256"
