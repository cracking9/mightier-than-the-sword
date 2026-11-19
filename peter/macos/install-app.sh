#!/bin/bash
# Builds /Applications/Mightier than the Sword.app from the house window template (window-main.swift: a verbatim copy of
# ~/Projects/ranch-kit/macos/window/main.swift; re-copy it on kit updates: find, ⌘W hide, quiet keys, frame rules, Hitching Post).
# The server is the launch agent blue.beard.mightier-than-the-sword on 42200 (peter/macos/install-server.sh), so no
# start helper. Signed with "Beard Blue Local Apps" so a rebuild keeps its macOS grants. Quits the running app first and rebuilds it in place.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
NAME="Mightier than the Sword"; ID=blue.beard.mightier-than-the-sword.window
A="/Applications/$NAME.app"
TMP="$(mktemp -d)"
swiftc -O -framework AppKit -framework WebKit -o "$TMP/window" "$HERE/window-main.swift"
SIGN=$(security find-identity -p codesigning 2>/dev/null | awk '/"Beard Blue Local Apps"/ {print $2; exit}')
[ -n "$SIGN" ] || { echo "Signing identity missing; not installing ad hoc"; exit 1; }
osascript -e "tell application id \"$ID\" to quit" >/dev/null 2>&1 || true
mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
cp "$TMP/window" "$A/Contents/MacOS/window"
[ -f "$HERE/icon.icns" ] && cp "$HERE/icon.icns" "$A/Contents/Resources/icon.icns"
/opt/homebrew/bin/python3.13 - "$A/Contents/Info.plist" "$NAME" "$ID" <<'PY'
import plistlib, sys
out, name, ident = sys.argv[1:]
plistlib.dump({'CFBundleName': name, 'CFBundleDisplayName': name, 'CFBundleIdentifier': ident,
               'CFBundleExecutable': 'window', 'CFBundleIconFile': 'icon', 'CFBundlePackageType': 'APPL',
               'CFBundleVersion': '1', 'CFBundleShortVersionString': '1.0', 'LSMinimumSystemVersion': '13.0',
               'NSHighResolutionCapable': True, 'NSAppTransportSecurity': {'NSAllowsLocalNetworking': True},
               'CFBundleURLTypes': [{'CFBundleURLName': f'{name} window', 'CFBundleURLSchemes': ['mightier-window']}],
               'WAName': name, 'WAScheme': 'mightier-window', 'WAPort': '42200', 'WAHealth': 'api/health', 'WAGlass': '1'}, open(out, 'wb'))
PY
codesign --force --sign "$SIGN" --identifier "$ID" "$A"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$A"
echo "Installed $A"
