#!/bin/sh
# Update the scripts AND quote pages on a Kindle that already has the clock,
# keeping its time zone. Stop the clock on the Kindle first.
#   kindle/update-all.sh [/Volumes/Kindle]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
K=${1:-/Volumes/Kindle}
NEW=$HERE/build/literaryclock/images
OLD=$K/literaryclock/images
[ -d "$OLD" ] || { echo "No Literary Clock at $K"; exit 1; }
[ -w "$K/documents" ] || { echo "$K is read-only: run mount.sh first"; exit 1; }
n=$(find "$NEW" -name '*.png' | wc -l | tr -d ' ')
[ "$n" -gt 5000 ] || { echo "Only $n pages in $NEW: run render.py first"; exit 1; }
sh "$HERE/update-scripts.sh" "$K"
echo "Copying $n pages (a few minutes)..."
# Copies changed pages and removes ones no longer used. No macOS metadata.
rsync -r --checksum --inplace --delete --exclude '._*' "$NEW/" "$OLD/"
find "$OLD" -name '._*' -delete
mkdir -p "$K/update.bin.tmp.partial"
sync
diff -rq "$NEW" "$OLD"
echo "All $n pages verified. Safe to eject."
