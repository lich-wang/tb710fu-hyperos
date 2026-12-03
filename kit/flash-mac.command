#!/bin/bash
# TB710FU 刷机工具（macOS，Apple 芯片）：双击运行，或在终端里 ./flash-mac.command
# 第一次运行先用 curl 下载运行时（Python + edl + aria2c，地址和 sha256 见 kit/bootstrap.txt），其余依赖在“环境检查”里下载。
here="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$here/kit/kit.py" ]; then KIT="$here"; else KIT="$(dirname "$here")"; fi
PLAT=macos-arm64; RT="$KIT/runtime/$PLAT"; PY="$RT/python/bin/python3"
fail() { echo "$1"; read -r -p "按回车键退出…" _; exit 1; }
[ "$(uname -m)" = "arm64" ] || fail "这个工具包只有 Apple 芯片（arm64）Mac 的运行时。"
xattr -dr com.apple.quarantine "$KIT" 2>/dev/null
if [ ! -x "$PY" ]; then
  line=$(awk -v p="$PLAT" '$1==p' "$KIT/kit/bootstrap.txt" 2>/dev/null)
  [ -n "$line" ] || fail "kit/bootstrap.txt 里没有运行时的下载地址：请从 GitHub Release 下载工具包。"
  read -r _ url sha bytes <<< "$line"
  mkdir -p "$KIT/downloads" "$RT"; f="$KIT/downloads/${url##*/}"
  echo "第一次运行：下载运行时（$((bytes / 1048576)) MiB）…"
  curl -fL -C - --retry 20 --retry-all-errors -o "$f" "$url" || fail "下载失败：检查网络后重新运行。"
  echo "$sha  $f" | shasum -a 256 -c --quiet || { rm -f "$f"; fail "运行时的 sha256 不对，已删除，请重新运行。"; }
  tar -xzf "$f" -C "$RT" || fail "解压失败"
  mkdir -p "$RT/.installed" && printf '{"sha256": "%s", "url": "%s"}' "$sha" "$url" > "$RT/.installed/runtime.json"
  xattr -dr com.apple.quarantine "$RT" 2>/dev/null
fi
exec "$PY" -E -s -X utf8 "$KIT/kit/kit.py" "$@"
