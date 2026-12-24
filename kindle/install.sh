#!/bin/sh
# Copy the clock onto a mounted, jailbroken Kindle 4.
#   kindle/install.sh [/Volumes/Kindle]
# Needs kindle/build/literaryclock/images (run kindle/render.py first) and
# kindle/build/KUAL-KDK-1.0.azw2 (the KUAL launcher for the Kindle 4).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
K=${1:-/Volumes/Kindle}

[ -d "$K/documents" ] || { echo "No Kindle at $K"; exit 1; }
touch "$K/.write-test" 2>/dev/null || { echo "$K is read-only; remount it writable first"; exit 1; }
rm -f "$K/.write-test"

# KUAL launcher (shows up as a book called KUAL).
cp -X "$HERE/build/KUAL-KDK-1.0.azw2" "$K/documents/"

# The clock's KUAL menu and scripts.
mkdir -p "$K/extensions"
rm -rf "$K/extensions/literaryclock"
cp -RX "$HERE/extension/literaryclock" "$K/extensions/"
date +%Y-%m-%d >"$K/extensions/literaryclock/installed.txt"	# used by Set time

# Images: replace the whole set.
mkdir -p "$K/literaryclock"
rm -rf "$K/literaryclock/images"
cp -RX "$HERE/build/literaryclock/images" "$K/literaryclock/"

# Block Amazon's automatic updates (firmware 4.x and 5.0-5.10): an empty folder with this name.
mkdir -p "$K/update.bin.tmp.partial"

# macOS leaves ._ metadata files on FAT drives; the Kindle doesn't need them.
find "$K/documents" "$K/extensions" "$K/literaryclock" -name '._*' -delete 2>/dev/null || true
rm -f "$K/._update.bin.tmp.partial"
sync

n=$(ls "$K/literaryclock/images" | wc -l | tr -d ' ')
echo "Installed: KUAL, extensions/literaryclock, $n images, update block."
