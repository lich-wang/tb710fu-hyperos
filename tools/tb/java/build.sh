#!/usr/bin/env bash
# Regenerate tools/tb/smali/penhaptic/ from TbPenHaptic.java (#247). Needs a JDK (javac), the Android SDK
# platform android-36 (android.jar) and build-tools (d8), and apktool. stub/ holds compile-only signatures of the
# hidden framework classes the helper calls (they are not packaged: system_server has the real ones).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sdk=${ANDROID_HOME:-$HOME/Library/Android/sdk}
aj=$sdk/platforms/android-36/android.jar
d8=$(ls -d "$sdk"/build-tools/*/ | sort -V | tail -1)d8
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
javac --release 17 -cp "$aj" -d "$tmp/stub" "$here"/stub/android/*/*.java
javac --release 17 -Xlint:-options -cp "$aj:$tmp/stub" -d "$tmp/cls" "$here/TbPenHaptic.java"
mkdir "$tmp/dex"
"$d8" --min-api 35 --release --lib "$aj" --classpath "$tmp/stub" --output "$tmp/dex" "$tmp"/cls/com/android/server/input/*.class
(cd "$tmp/dex" && zip -q ../dex.jar classes.dex)
apktool d -r -f -o "$tmp/dec" "$tmp/dex.jar" >/dev/null
out=$here/../smali/penhaptic
rm -rf "$out"
mkdir -p "$out"
cp "$tmp"/dec/smali/com/android/server/input/*.smali "$out/"
ls "$out"
