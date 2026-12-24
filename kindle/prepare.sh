#!/bin/bash
# Put everything a new Kindle 4 needs on its drive in one go: the jailbreak, KUAL
# and the clock. The jailbreak only takes effect after a restart on the Kindle.
#   kindle/prepare.sh [/Volumes/Kindle]
# Set CLOCK_TZ for a time zone other than the one in clock.conf, e.g. Eastern:
#   CLOCK_TZ=EST5EDT,M3.2.0,M11.1.0 kindle/prepare.sh
# Needs kindle/build/jailbreak (contents of K4-Jailbreak.zip).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
K=${1:-/Volumes/Kindle}
JB=$HERE/build/jailbreak

for f in data.tar.gz ENABLE_DIAGS diagnostic_logs/device_info.xml; do
	[ -e "$JB/$f" ] || { echo "Missing $JB/$f"; exit 1; }
done
[ -d "$K/documents" ] || { echo "No Kindle at $K"; exit 1; }
# The jailbreak is for the Kindle 4 without a touchscreen only.
serial=${KINDLE_SERIAL:-$(ioreg -p IOUSB -l -w0 | grep '"USB Serial Number"' | grep -Eo '"[B9][0-9A-Z]{15}"' | tr -d '"' | sort -u)}
case $serial in
	*$'\n'*) echo "More than one Kindle is plugged in; use one at a time."; exit 1;;
	B00E*|B023*|9023*) echo "Kindle 4 confirmed (serial starts ${serial:0:4}).";;
	*) echo "Not recognised as a Kindle 4 (serial starts '${serial:0:4}'). Nothing copied."; exit 1;;
esac
free=$(df -m "$K" | awk 'NR==2 {print $4}')
[ "$free" -ge 150 ] || { echo "Only ${free} MB free; the clock needs about 150 MB."; exit 1; }

# Clock and launcher first, jailbreak trigger files last.
sh "$HERE/install.sh" "$K"
conf=$(cat "$HERE/extension/literaryclock/clock.conf")
if [ -n "${CLOCK_TZ:-}" ]; then
	conf=$(echo "$conf" | sed "s|^TZ=.*|TZ=\"$CLOCK_TZ\"|")
	echo "$conf" >"$K/extensions/literaryclock/clock.conf"
	rm -f "$K/extensions/literaryclock/._clock.conf"
fi
mkdir -p "$K/diagnostic_logs"
cp -X "$JB/diagnostic_logs/device_info.xml" "$K/diagnostic_logs/"
cp -X "$JB/data.tar.gz" "$JB/ENABLE_DIAGS" "$K/"
rm -f "$K/._data.tar.gz" "$K/._ENABLE_DIAGS" "$K/._diagnostic_logs" "$K/diagnostic_logs/._device_info.xml"
sync

cmp "$JB/data.tar.gz" "$K/data.tar.gz"
cmp "$HERE/build/KUAL-KDK-1.0.azw2" "$K/documents/KUAL-KDK-1.0.azw2"
diff -r -x clock.conf -x installed.txt "$HERE/extension/literaryclock" "$K/extensions/literaryclock"
[ "$conf" = "$(cat "$K/extensions/literaryclock/clock.conf")" ]
echo "Time zone: $(grep '^TZ=' "$K/extensions/literaryclock/clock.conf")"
diff -rq "$HERE/build/literaryclock/images" "$K/literaryclock/images"
echo "All files verified. Safe to eject."
