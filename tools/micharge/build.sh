#!/bin/sh
# Build the prebuilt micharge (arm64, Android API 34) with the Android NDK.
#   ANDROID_NDK_HOME=<ndk> tools/micharge/build.sh
# The checked-in micharge was built with NDK $NDK_REVISION below and matches micharge.sha256; the vendor step
# only uses the checked-in binary, it never builds. Another NDK revision is refused: its output differs.
# A changed micharge.c gives a new binary: update micharge.sha256 with it.
set -eu
NDK_REVISION=30.0.16248370
here=$(cd "$(dirname "$0")" && pwd)
ndk=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME to the Android NDK}
rev=$(sed -n 's/^Pkg\.Revision *= *//p' "$ndk/source.properties")
if [ "$rev" != "$NDK_REVISION" ]; then
    echo "NDK $rev: micharge is built with NDK $NDK_REVISION" >&2
    exit 1
fi
host=$(ls "$ndk/toolchains/llvm/prebuilt" | head -n 1)
cc="$ndk/toolchains/llvm/prebuilt/$host/bin/clang"
cd "$here"
"$cc" --target=aarch64-linux-android34 -O2 -Wall -Wextra -Werror \
    -ffile-prefix-map="$here"=. -fno-ident -Wl,--build-id=none -Wl,-z,max-page-size=4096 -s \
    -o micharge.new micharge.c -lbinder_ndk -llog -ldl
# Check the new binary before it replaces the checked-in one: a mismatch keeps micharge and leaves micharge.new.
got=$( (shasum -a 256 micharge.new 2>/dev/null || sha256sum micharge.new) | cut -d' ' -f1)
want=$(cut -d' ' -f1 micharge.sha256)
if [ "$got" != "$want" ]; then
    echo "micharge.new $got: differs from micharge.sha256 ($want); micharge kept" >&2
    exit 1
fi
mv micharge.new micharge
echo "micharge $got: matches micharge.sha256"
