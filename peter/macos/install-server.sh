#!/bin/zsh
# Install or reload the launch agent that serves Mightier than the Sword on 127.0.0.1:42200,
# and the tailnet-only HTTPS entry (never Funnel).
set -euo pipefail
here=${0:A:h}
label=blue.beard.mightier-than-the-sword
dest=~/Library/LaunchAgents/$label.plist
mkdir -p ~/Library/Logs/mightier-than-the-sword
cp "$here/$label.plist" "$dest"
launchctl bootout gui/$(id -u)/$label 2>/dev/null || true
launchctl bootstrap gui/$(id -u) "$dest"
/Applications/Tailscale.app/Contents/MacOS/Tailscale serve --bg --https=42200 http://127.0.0.1:42200
echo "Serving on http://127.0.0.1:42200 and https://jaunt.tailc02ac4.ts.net:42200 (tailnet only)"
