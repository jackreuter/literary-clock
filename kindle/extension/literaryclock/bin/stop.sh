#!/bin/sh
# Stop the clock and let the Kindle sleep normally again.
PIDFILE=/var/tmp/literaryclock.pid
if [ -f "$PIDFILE" ]; then
	kill "$(cat "$PIDFILE")" >/dev/null 2>&1
	rm -f "$PIDFILE"
fi
# Catch any copy started some other way.
for pid in $(ps | grep 'literaryclock/bin/clock.sh' | grep -v grep | awk '{print $1}'); do
	kill "$pid" >/dev/null 2>&1
done
lipc-set-prop com.lab126.powerd preventScreenSaver 0 >/dev/null 2>&1
[ "$1" = "quiet" ] || eips 1 38 "Literary Clock stopped." >/dev/null 2>&1
