#!/bin/bash
# TB710FU 刷机工具（macOS，Apple 芯片）：双击运行，或在终端里 ./flash-mac.command
# 运行时（Python + edl + aria2c）不是 kit/bootstrap.txt 写的那一份、或缺了 Python / aria2c 时（第一次运行、解压中断、工具包升级），先用 curl
# 下载、核对 sha256、解压；其余依赖在工具里的“环境检查”下载。
here="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$here/kit/kit.py" ]; then KIT="$here"; else KIT="$(dirname "$here")"; fi
PLAT=macos-arm64; RT="$KIT/runtime/$PLAT"; PY="$RT/python/bin/python3"; STAMP="$RT/.installed/runtime.json"
fail() { echo "$1"; read -r -p "按回车键退出…" _; exit 1; }
[ "$(uname -m)" = "arm64" ] || fail "这个工具包只有 Apple 芯片（arm64）Mac 的运行时。"
xattr -dr com.apple.quarantine "$KIT" 2>/dev/null
line=$(awk -v p="$PLAT" '$1==p' "$KIT/kit/bootstrap.txt" 2>/dev/null)
if [ -z "$line" ]; then
  [ -x "$PY" ] || fail "kit/bootstrap.txt 里没有运行时的下载地址：请从 GitHub Release 下载工具包。"
else
  read -r _ url sha bytes <<< "$line"
  if [ ! -x "$PY" ] || [ ! -x "$RT/bin/aria2c" ] || ! grep -q "\"$sha\"" "$STAMP" 2>/dev/null; then
    rm -f "$STAMP"
    mkdir -p "$KIT/downloads" "$RT"; f="$KIT/downloads/${url##*/}"
    if ! { [ -f "$f" ] && echo "$sha  $f" | shasum -a 256 -c --quiet >/dev/null 2>&1; }; then
      echo "下载运行时（$((bytes / 1048576)) MiB）…"
      curl -fL -C - --retry 20 --retry-all-errors -o "$f" "$url" || fail "下载失败：检查网络后重新运行。"
      echo "$sha  $f" | shasum -a 256 -c --quiet >/dev/null 2>&1 || { rm -f "$f"; fail "运行时的 sha256 不对，已删除，请重新运行。"; }
    fi
    rm -rf "$RT/python" "$RT/bin" "$RT/lib"
    tar -xzf "$f" -C "$RT" || fail "解压失败：重新运行会再解压一次。"
    mkdir -p "$RT/.installed" && printf '{"sha256": "%s", "url": "%s", "paths": ["python", "bin", "lib"]}' "$sha" "$url" > "$STAMP"
    xattr -dr com.apple.quarantine "$RT" 2>/dev/null
  fi
fi
exec "$PY" -E -s -X utf8 "$KIT/kit/kit.py" "$@"
