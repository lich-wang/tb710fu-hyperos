#!/bin/bash
# Download the pinned toolchain sources of sources.txt into <dir> and check their sha256.
set -euo pipefail
DIR=$(mkdir -p "$1" && cd "$1" && pwd)
tr -d '\r' < "$(dirname "$0")/sources.txt" | grep -v '^#' | while read -r name sha url; do
    [ -n "$name" ] || continue
    [ -f "$DIR/$name" ] || curl -fsSL --retry 5 -o "$DIR/$name" "$url"
    echo "$sha  $DIR/$name" | sha256sum -c --quiet 2>/dev/null || echo "$sha  $DIR/$name" | shasum -a 256 -c --quiet
done
echo "sources ok"
