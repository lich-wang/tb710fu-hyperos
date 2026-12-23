#!/bin/sh
# Build the prebuilt libtbmisoundstub.so (arm64, Android API 34) with the Android NDK.
#   ANDROID_NDK_HOME=<ndk> tools/misoundstub/build.sh
# The checked-in library was built with NDK $NDK_REVISION below and matches libtbmisoundstub.so.sha256; the
# vendor step only uses the checked-in file, it never builds. Another NDK revision is refused: its output
# differs. A changed misoundstub.c gives a new library: update libtbmisoundstub.so.sha256 with it.
set -eu
NDK_REVISION=30.0.16248370
here=$(cd "$(dirname "$0")" && pwd)
ndk=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME to the Android NDK}
rev=$(sed -n 's/^Pkg\.Revision *= *//p' "$ndk/source.properties")
if [ "$rev" != "$NDK_REVISION" ]; then
    echo "NDK $rev: libtbmisoundstub.so is built with NDK $NDK_REVISION" >&2
    exit 1
fi
host=$(ls "$ndk/toolchains/llvm/prebuilt" | head -n 1)
cc="$ndk/toolchains/llvm/prebuilt/$host/bin/clang"
cd "$here"
"$cc" --target=aarch64-linux-android34 -O2 -Wall -Wextra -Werror -fPIC -shared -fvisibility=hidden \
    -ffile-prefix-map="$here"=. -fno-ident -Wl,--build-id=none -Wl,-z,max-page-size=4096 \
    -Wl,-soname,libtbmisoundstub.so -s -o libtbmisoundstub.so.new misoundstub.c -llog
# Check the new library before it replaces the checked-in one: a mismatch keeps the old one and leaves .new.
got=$( (shasum -a 256 libtbmisoundstub.so.new 2>/dev/null || sha256sum libtbmisoundstub.so.new) | cut -d' ' -f1)
want=$(cut -d' ' -f1 libtbmisoundstub.so.sha256 2>/dev/null || true)
if [ "$got" != "$want" ]; then
    echo "libtbmisoundstub.so.new $got: differs from libtbmisoundstub.so.sha256 ($want); libtbmisoundstub.so kept" >&2
    exit 1
fi
mv libtbmisoundstub.so.new libtbmisoundstub.so
echo "libtbmisoundstub.so $got: matches libtbmisoundstub.so.sha256"
