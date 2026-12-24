#!/bin/sh
# Update just the menu and scripts on a Kindle that already has the clock, keeping
# its own clock.conf (time zone) and images.
#   kindle/update-scripts.sh [/Volumes/Kindle]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
X=${1:-/Volumes/Kindle}/extensions/literaryclock
[ -f "$X/clock.conf" ] || { echo "No Literary Clock at $X"; exit 1; }
conf=$(cat "$X/clock.conf")
cp -RX "$HERE/extension/literaryclock/" "$X/"
echo "$conf" >"$X/clock.conf"
date +%Y-%m-%d >"$X/installed.txt"
find "$X" -name '._*' -delete
sync
diff -r -x clock.conf -x installed.txt "$HERE/extension/literaryclock" "$X"
echo "Scripts updated. $(grep '^TZ=' "$X/clock.conf"), date $(cat "$X/installed.txt")"
