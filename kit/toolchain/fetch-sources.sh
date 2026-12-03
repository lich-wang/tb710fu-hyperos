#!/bin/bash
# Download the pinned toolchain sources of sources.txt into <dir> and check their sha256. A cached file that does
# not match is fetched again; a download only becomes the cached file after it matched.
set -euo pipefail
DIR=$(mkdir -p "$1" && cd "$1" && pwd)
sha_ok() { (echo "$2  $1" | sha256sum -c --quiet >/dev/null 2>&1) || (echo "$2  $1" | shasum -a 256 -c --quiet >/dev/null 2>&1); }
tr -d '\r' < "$(dirname "$0")/sources.txt" | grep -v '^#' | while read -r name sha url; do
    [ -n "$name" ] || continue
    f="$DIR/$name"
    if [ -f "$f" ] && sha_ok "$f" "$sha"; then continue; fi
    rm -f "$f" "$f.part"
    curl -fsSL --retry 5 -o "$f.part" "$url"
    sha_ok "$f.part" "$sha" || { rm -f "$f.part"; echo "sha256 mismatch: $name ($url)" >&2; exit 1; }
    mv "$f.part" "$f"
done
echo "sources ok"
