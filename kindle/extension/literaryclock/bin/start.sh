#!/bin/sh
# Start the clock in the background. (The Kindle 4's shell has no nohup, setsid
# or `command`, so keep this to plain sh.)
EXT=/mnt/us/extensions/literaryclock
PIDFILE=/var/tmp/literaryclock.pid
LOG=/mnt/us/literaryclock/clock.log

sh "$EXT/bin/stop.sh" quiet
echo "$(date -u) start.sh" >>"$LOG"

lipc-set-prop com.lab126.powerd preventScreenSaver 1 >/dev/null 2>&1

# Ignore hangups so closing KUAL doesn't take the clock with it.
( trap '' HUP; exec sh "$EXT/bin/clock.sh" ) >>"$LOG" 2>&1 </dev/null &
echo $! >"$PIDFILE"
