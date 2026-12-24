#!/bin/bash
# Remount a plugged-in Kindle as writable (recent macOS mounts it read-only).
#   sudo kindle/mount.sh
set -eu
[ "$(id -u)" = 0 ] && [ -n "${SUDO_UID:-}" ] || { echo "Run with sudo: sudo $0"; exit 1; }

found=()
for d in $(diskutil list external physical | awk '/^ +[0-9]+:/ {print $NF}' | sort -u); do
	info=$(diskutil info "$d" 2>/dev/null) || continue
	echo "$info" | grep -Eq 'Volume Name: +Kindle *$' || continue
	echo "$info" | grep -Eqi 'Personality: +.*(FAT|MS-DOS)' || continue
	found+=("$d")
done
[ ${#found[@]} -ne 0 ] || { echo "No Kindle drive found. Is it plugged in and awake?"; exit 1; }
[ ${#found[@]} -eq 1 ] || { echo "More than one Kindle found (${found[*]}). Plug in one at a time."; exit 1; }

dev=/dev/${found[0]}
diskutil unmount "$dev" >/dev/null 2>&1 || true
mkdir -p /Volumes/Kindle
mount_msdos -u "$SUDO_UID" -g "$SUDO_GID" "$dev" /Volumes/Kindle
echo "Mounted $dev at /Volumes/Kindle (writable)."
