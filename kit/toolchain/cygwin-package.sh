#!/bin/bash
# Pack the Windows build toolchain asset from a *runtime* Cygwin root (installed with only the runtime packages,
# see kit/toolchain/cygwin-packages.txt) plus the tools built by cygwin-build.sh and the kit's wrappers.
# Symlinks are dereferenced (tar -h): Cygwin symlinks are special files that do not survive a plain copy.
# Usage (inside Cygwin): cygwin-package.sh <runtime-root> <cygwin-build output> <wrappers dir> <out .tar.gz>
set -euo pipefail
RTROOT=$(cd "$1" && pwd); BUILT=$(cd "$2" && pwd); WRAP=$(cd "$3" && pwd); OUT=$4
STAGE=$(mktemp -d); trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/cygwin"
# dangling symlinks (their target is not installed) cannot be dereferenced: leave them out
( cd "$RTROOT" && find ./bin ./etc ./lib ./usr -xtype l ) > "$STAGE/dangling"
( cd "$RTROOT" && tar -chf - --exclude-from="$STAGE/dangling" --exclude=./var/cache --exclude=./usr/share/doc --exclude=./usr/share/man \
    --exclude=./usr/share/info --exclude=./usr/share/locale --exclude=./usr/include --exclude='*.a' \
    --exclude=./etc/setup --exclude=./usr/lib/python3.12/test --exclude='__pycache__' \
    ./bin ./etc ./lib ./usr ) | tar -xf - -C "$STAGE/cygwin"
mkdir -p "$STAGE/cygwin/usr/local/bin" "$STAGE/cygwin/tmp"
cp "$BUILT"/bin/*.exe "$STAGE/cygwin/usr/local/bin/"
cp "$WRAP"/* "$STAGE/cygwin/usr/local/bin/"
chmod +x "$STAGE/cygwin/usr/local/bin/"*
# every Cygwin DLL (cyg*.dll) the built tools load must be in the runtime root; Windows' own DLLs (system32,
# api-ms-win-* API sets, wherever cygcheck happens to find them on this machine) are not ours to ship
missing=$(for f in "$STAGE"/cygwin/usr/local/bin/*.exe; do cygcheck "$f" 2>/dev/null; done \
    | sed 's/^ *//' | tr '\\' '/' | awk -F/ '{print $NF}' | grep -i '^cyg.*\.dll$' | sort -u \
    | while read -r d; do [ -e "$STAGE/cygwin/bin/$d" ] || echo "$d"; done)
[ -z "$missing" ] || { echo "DLLs missing from the runtime root:"; echo "$missing"; exit 1; }
mkdir -p "$(dirname "$OUT")"
tar -czf "$OUT" -C "$STAGE" cygwin
ls -la "$OUT"
