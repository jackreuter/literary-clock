#!/bin/sh
# Show what time the clock thinks it is, so the time zone setting can be checked.
# Draws after a short delay, once KUAL has closed and the home screen has redrawn,
# and also writes the result to literaryclock/timecheck.txt on the Kindle drive.
EXT=/mnt/us/extensions/literaryclock
. "$EXT/clock.conf"
(
	sleep 4
	UTC=$(date -u +%H:%M)
	export TZ
	LOCAL=$(date +%H:%M)
	{
		echo "Clock time: $LOCAL"
		echo "Kindle UTC: $UTC"
		echo "TZ: $TZ"
		echo "date: $(date)"
	} >/mnt/us/literaryclock/timecheck.txt 2>&1
	eips -c >/dev/null 2>&1
	sleep 1
	eips 2 4 "Literary Clock time check" >/dev/null 2>&1
	eips 2 7 "Clock time:  $LOCAL" >/dev/null 2>&1
	eips 2 9 "Kindle UTC:  $UTC" >/dev/null 2>&1
	eips 2 11 "TZ: $TZ" >/dev/null 2>&1
	eips 2 14 "Wrong? Edit extensions/literaryclock/clock.conf" >/dev/null 2>&1
	eips 2 16 "Press any button to go back." >/dev/null 2>&1
) >/dev/null 2>&1 </dev/null &
