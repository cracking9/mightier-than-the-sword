#!/bin/bash
# Makes every icon size from the Midjourney render in peter/icon-src/icon.png: the web and iPad icons in
# peter/web/icons/ and peter/macos/icon.icns. Then run peter/macos/install-app.sh to put it on the window app.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; S="$HERE/../web/icons"
TMP="$(mktemp -d)"; IS="$TMP/icon.iconset"; mkdir -p "$IS"
swiftc -O -framework AppKit -o "$TMP/make_icon" "$HERE/make_icon.swift"
"$TMP/make_icon" "$HERE/../icon-src/icon.png" "$TMP"
cp "$TMP"/icon-180.png "$TMP"/icon-192.png "$TMP"/icon-512.png "$S/"
for s in 16 32 128 256 512; do
  sips -z $s $s "$TMP/icon-1024.png" --out "$IS/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$TMP/icon-1024.png" --out "$IS/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$IS" -o "$HERE/icon.icns"
echo "icons made"
