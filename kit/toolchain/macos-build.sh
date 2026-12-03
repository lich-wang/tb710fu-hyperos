#!/bin/bash
# Build the macOS (arm64) native tools of the kit from pinned sources. Libraries are linked statically, so the
# programs only need the system (libSystem, libz, libxml2) and run on any macOS 13+ Apple-silicon Mac.
#   toolchain/: lz4 1.10.0, zstd 1.5.7, erofs-utils 1.9.4 (mkfs/fsck/dump.erofs), e2fsprogs 1.47.4
#   runtime/:   aria2c 1.37.0 (AppleTLS), libusb 1.0.30 (dylib for pyusb / edl)
# Needs Xcode command line tools, autoconf, automake, libtool, pkg-config.
# Usage: macos-build.sh <source-tarball-dir> <toolchain-out> <runtime-out>
set -euo pipefail
SRC=$(cd "$1" && pwd)
TOUT=$(mkdir -p "$2" && cd "$2" && pwd); ROUT=$(mkdir -p "$3" && cd "$3" && pwd)
WORK=$(mktemp -d); PREFIX=$WORK/prefix; JOBS=$(sysctl -n hw.ncpu)
export MACOSX_DEPLOYMENT_TARGET=13.0 CFLAGS="-O2 -arch arm64" LDFLAGS="-arch arm64"
# pkg-config sees only the libraries built here, never Homebrew / MacPorts ones (they would end up linked dynamically)
export PKG_CONFIG_LIBDIR="$PREFIX/lib/pkgconfig" PKG_CONFIG_PATH=
trap 'rm -rf "$WORK"' EXIT

check() { echo "$2  $SRC/$1" | shasum -a 256 -c --quiet || { echo "sha256 mismatch: $1" >&2; exit 1; }; }
check lz4-1.10.0.tar.gz          537512904744b35e232912055ccf8ec66d768639ff3abe5788d90d792ec5f48b
check zstd-1.5.7.tar.gz          eb33e51f49a15e023950cd7825ca74a4a2b43db8354825ac24fc1b7ee09e6fa3
check xz-5.8.1.tar.gz            507825b599356c10dca1cd720c9d0d0c9d5400b9de300af00e4d1ea150795543
check erofs-utils-1.9.4.tar.gz   7d135aa2550326a5acf20f53c518aea5a8900015ce50700044e40f818c31dd80
check e2fsprogs-1.47.4.tar.xz    fd5bf388cbdbe006a3d3b318d983b2948382440acc85a87f1e7d108653e8db0b
check aria2-1.37.0.tar.xz        60a420ad7085eb616cb6e2bdf0a7206d68ff3d37fb5a956dc44242eb2f79b66b
check libusb-1.0.30.tar.bz2      fea36f34f9156400209595e300840767ab1a385ede1dc7ee893015aea9c6dbaf

cd "$WORK"; mkdir -p "$PREFIX/lib" "$PREFIX/include"
tar xf "$SRC/lz4-1.10.0.tar.gz"
make -C lz4-1.10.0/lib -j"$JOBS" liblz4.a && make -C lz4-1.10.0/programs -j"$JOBS" lz4
cp lz4-1.10.0/lib/liblz4.a "$PREFIX/lib/"; cp lz4-1.10.0/lib/lz4*.h "$PREFIX/include/"

tar xf "$SRC/zstd-1.5.7.tar.gz"
make -C zstd-1.5.7/lib -j"$JOBS" libzstd.a && make -C zstd-1.5.7/programs -j"$JOBS" zstd
cp zstd-1.5.7/lib/libzstd.a "$PREFIX/lib/"; cp zstd-1.5.7/lib/zstd.h zstd-1.5.7/lib/zstd_errors.h zstd-1.5.7/lib/zdict.h "$PREFIX/include/"

tar xf "$SRC/xz-5.8.1.tar.gz"
(cd xz-5.8.1 && ./configure --prefix="$PREFIX" --disable-shared --disable-xz --disable-xzdec --disable-lzmadec \
    --disable-lzmainfo --disable-scripts --disable-doc --disable-nls && make -j"$JOBS" && make install)

tar xf "$SRC/erofs-utils-1.9.4.tar.gz"
(cd erofs-utils-1.9.4 && ./autogen.sh && ./configure --disable-fuse --enable-lz4 --enable-lzma --with-libzstd \
    --without-libcurl --without-openssl --without-libxml2 --without-xxhash --without-json-c --without-libdeflate \
    --without-qpl --without-uuid --without-selinux --disable-shared \
    CPPFLAGS="-I$PREFIX/include" LDFLAGS="$LDFLAGS -L$PREFIX/lib" \
    liblz4_CFLAGS="-I$PREFIX/include" liblz4_LIBS="$PREFIX/lib/liblz4.a" \
    liblzma_CFLAGS="-I$PREFIX/include" liblzma_LIBS="$PREFIX/lib/liblzma.a" \
    libzstd_CFLAGS="-I$PREFIX/include" libzstd_LIBS="$PREFIX/lib/libzstd.a" && make -j"$JOBS")

tar xf "$SRC/e2fsprogs-1.47.4.tar.xz"
(cd e2fsprogs-1.47.4 && ./configure --disable-nls --disable-fuse2fs --disable-defrag --disable-uuidd && make -j"$JOBS")

tar xf "$SRC/aria2-1.37.0.tar.xz"
(cd aria2-1.37.0 && ./configure --with-appletls --without-gnutls --without-openssl --without-libssh2 \
    --without-sqlite3 --without-libcares --without-libxml2 --without-libexpat --disable-nls ARIA2_STATIC=no \
    && make -j"$JOBS")

tar xf "$SRC/libusb-1.0.30.tar.bz2"
(cd libusb-1.0.30 && ./configure --disable-static && make -j"$JOBS")

mkdir -p "$TOUT/bin" "$ROUT/bin" "$ROUT/lib"
cp lz4-1.10.0/programs/lz4 zstd-1.5.7/programs/zstd "$TOUT/bin/"
cp erofs-utils-1.9.4/mkfs/mkfs.erofs erofs-utils-1.9.4/fsck/fsck.erofs erofs-utils-1.9.4/dump/dump.erofs "$TOUT/bin/"
for t in debugfs/debugfs e2fsck/e2fsck resize/resize2fs misc/dumpe2fs misc/mke2fs misc/tune2fs; do cp "e2fsprogs-1.47.4/$t" "$TOUT/bin/"; done
cp aria2-1.37.0/src/aria2c "$ROUT/bin/"
cp libusb-1.0.30/libusb/.libs/libusb-1.0.0.dylib "$ROUT/lib/libusb-1.0.dylib"
install_name_tool -id @loader_path/libusb-1.0.dylib "$ROUT/lib/libusb-1.0.dylib"
cp libusb-1.0.30/COPYING "$ROUT/lib/LIBUSB-COPYING"
for f in "$TOUT"/bin/* "$ROUT"/bin/* "$ROUT/lib/libusb-1.0.dylib"; do
    if otool -L "$f" | tail -n +2 | grep -v -E '^[[:space:]]+(/usr/lib/|/System/|@loader_path/)' | grep -q .; then
        echo "non-system library in $f:" >&2; otool -L "$f" >&2; exit 1
    fi
    codesign -f -s - "$f"
done
"$TOUT/bin/mkfs.erofs" --version | head -1; "$TOUT/bin/debugfs" -V 2>&1 | head -1; "$ROUT/bin/aria2c" --version | head -1
