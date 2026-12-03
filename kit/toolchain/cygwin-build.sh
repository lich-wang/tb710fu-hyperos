#!/bin/bash
# Build the Windows (Cygwin, x86_64) image tools of the kit from pinned sources:
#   lz4 1.10.0 (static, linked into erofs-utils so lz4hc output matches macOS), zstd 1.5.7 (static),
#   erofs-utils 1.9.4 (mkfs.erofs, fsck.erofs, dump.erofs), e2fsprogs 1.47.4 (debugfs, e2fsck, resize2fs, dumpe2fs, mke2fs).
# Run inside a Cygwin with: gcc-core make autoconf automake libtool pkg-config libuuid-devel zlib-devel liblzma-devel.
# Usage: cygwin-build.sh <source-tarball-dir> <output-dir>
set -euo pipefail
SRC=$(cd "$1" && pwd); OUT=$(mkdir -p "$2" && cd "$2" && pwd)
WORK=$(mktemp -d); PREFIX=$WORK/prefix; JOBS=$(nproc)
trap 'rm -rf "$WORK"' EXIT

check() {   # sha256 of the pinned tarball
    echo "$2  $SRC/$1" | sha256sum -c --quiet || { echo "sha256 mismatch: $1" >&2; exit 1; }
}
check lz4-1.10.0.tar.gz          537512904744b35e232912055ccf8ec66d768639ff3abe5788d90d792ec5f48b
check zstd-1.5.7.tar.gz          eb33e51f49a15e023950cd7825ca74a4a2b43db8354825ac24fc1b7ee09e6fa3
check erofs-utils-1.9.4.tar.gz   7d135aa2550326a5acf20f53c518aea5a8900015ce50700044e40f818c31dd80
check e2fsprogs-1.47.4.tar.xz    fd5bf388cbdbe006a3d3b318d983b2948382440acc85a87f1e7d108653e8db0b

cd "$WORK"
tar xf "$SRC/lz4-1.10.0.tar.gz"
make -C lz4-1.10.0/lib -j"$JOBS" liblz4.a
make -C lz4-1.10.0/programs -j"$JOBS" lz4
mkdir -p "$PREFIX/lib" "$PREFIX/include"
cp lz4-1.10.0/lib/liblz4.a "$PREFIX/lib/"; cp lz4-1.10.0/lib/lz4*.h "$PREFIX/include/"

tar xf "$SRC/zstd-1.5.7.tar.gz"
make -C zstd-1.5.7/lib -j"$JOBS" libzstd.a
make -C zstd-1.5.7/programs -j"$JOBS" zstd
cp zstd-1.5.7/lib/libzstd.a "$PREFIX/lib/"; cp zstd-1.5.7/lib/zstd.h zstd-1.5.7/lib/zstd_errors.h zstd-1.5.7/lib/zdict.h "$PREFIX/include/"

tar xf "$SRC/erofs-utils-1.9.4.tar.gz"
cd erofs-utils-1.9.4
./autogen.sh
./configure --disable-fuse --enable-lz4 --enable-lzma --with-libzstd --disable-shared \
    --without-libcurl --without-openssl --without-libxml2 --without-xxhash --without-json-c --without-libdeflate \
    --without-qpl --without-uuid --without-selinux \
    CPPFLAGS="-I$PREFIX/include" LDFLAGS="-L$PREFIX/lib" \
    liblz4_CFLAGS="-I$PREFIX/include" liblz4_LIBS="$PREFIX/lib/liblz4.a" \
    libzstd_CFLAGS="-I$PREFIX/include" libzstd_LIBS="$PREFIX/lib/libzstd.a"
make -j"$JOBS"
cd "$WORK"

tar xf "$SRC/e2fsprogs-1.47.4.tar.xz"
cd e2fsprogs-1.47.4
# lib/ext2fs/getsize.c calls the MSVCRT _get_osfhandle under __CYGWIN__; Cygwin's <io.h> has get_osfhandle
./configure --disable-nls --disable-fuse2fs --disable-defrag --disable-e2initrd-helper \
    --disable-uuidd CPPFLAGS="-include io.h -D_get_osfhandle=get_osfhandle"
make -j"$JOBS"
cd "$WORK"

mkdir -p "$OUT/bin"
cp lz4-1.10.0/programs/lz4.exe zstd-1.5.7/programs/zstd.exe "$OUT/bin/"
cp erofs-utils-1.9.4/mkfs/mkfs.erofs.exe erofs-utils-1.9.4/fsck/fsck.erofs.exe erofs-utils-1.9.4/dump/dump.erofs.exe "$OUT/bin/"
for t in debugfs/debugfs e2fsck/e2fsck resize/resize2fs misc/dumpe2fs misc/mke2fs misc/tune2fs; do
    cp "e2fsprogs-1.47.4/$t.exe" "$OUT/bin/"
done
"$OUT/bin/mkfs.erofs.exe" --version | head -1
"$OUT/bin/debugfs.exe" -V 2>&1 | head -1
"$OUT/bin/lz4.exe" --version
