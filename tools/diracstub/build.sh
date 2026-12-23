#!/bin/sh
# Build the prebuilt libtbdiracstub.so (arm64, Android API 34) with the Android NDK.
#   ANDROID_NDK_HOME=<ndk> tools/diracstub/build.sh
# The checked-in library was built with NDK $NDK_REVISION below and matches libtbdiracstub.so.sha256; the
# vendor step only uses the checked-in file, it never builds. Another NDK revision is refused: its output
# differs. A changed diracstub.c gives a new library: update libtbdiracstub.so.sha256 with it.
set -eu
NDK_REVISION=30.0.16248370
here=$(cd "$(dirname "$0")" && pwd)
ndk=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME to the Android NDK}
rev=$(sed -n 's/^Pkg\.Revision *= *//p' "$ndk/source.properties")
if [ "$rev" != "$NDK_REVISION" ]; then
    echo "NDK $rev: libtbdiracstub.so is built with NDK $NDK_REVISION" >&2
    exit 1
fi
host=$(ls "$ndk/toolchains/llvm/prebuilt" | head -n 1)
cc="$ndk/toolchains/llvm/prebuilt/$host/bin/clang"
cd "$here"
"$cc" --target=aarch64-linux-android34 -O2 -Wall -Wextra -Werror -fPIC -shared -fvisibility=hidden \
    -ffile-prefix-map="$here"=. -fno-ident -Wl,--build-id=none -Wl,-z,max-page-size=4096 \
    -Wl,-soname,libtbdiracstub.so -s -o libtbdiracstub.so.new diracstub.c -llog
# Check the new library before it replaces the checked-in one: a mismatch keeps the old one and leaves .new.
got=$( (shasum -a 256 libtbdiracstub.so.new 2>/dev/null || sha256sum libtbdiracstub.so.new) | cut -d' ' -f1)
want=$(cut -d' ' -f1 libtbdiracstub.so.sha256 2>/dev/null || true)
if [ "$got" != "$want" ]; then
    echo "libtbdiracstub.so.new $got: differs from libtbdiracstub.so.sha256 ($want); libtbdiracstub.so kept" >&2
    exit 1
fi
mv libtbdiracstub.so.new libtbdiracstub.so
echo "libtbdiracstub.so $got: matches libtbdiracstub.so.sha256"
