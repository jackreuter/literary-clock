#!/bin/sh
# KUAL "Sync time now": run the sync and show the result.
EXT=/mnt/us/extensions/literaryclock
. "$EXT/clock.conf"
export TZ
(
	trap '' HUP
	sleep 4
	eips -c
	eips 2 4 "Getting the time over Wi-Fi..."
	eips 2 6 "This can take up to two minutes."
	if sh "$EXT/bin/synctime.sh"; then r="Time set:"; else r="Could not get the time. Clock says:"; fi
	eips -c
	sleep 1
	eips 2 4 "$r"
	eips 2 6 "$(date '+%A %B %d %Y  %H:%M')"
	eips 2 9 "Wi-Fi is set up in Menu > Settings."
) >/dev/null 2>&1 </dev/null &
