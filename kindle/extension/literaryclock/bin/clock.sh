#!/bin/sh
# Show the image for the current minute, then wait for the next minute. Runs until killed.
EXT=/mnt/us/extensions/literaryclock
. "$EXT/clock.conf"
export TZ

LOG=/mnt/us/literaryclock/clock.log
log() { echo "$(date -u '+%Y-%m-%d %H:%M:%S') UTC  $*" >>"$LOG"; }
log "clock started (pid $$, TZ=$TZ, local time $(date +%H:%M))"

# Let KUAL close and the Kindle finish redrawing its home screen first.
sleep 4

# After a flat battery the Kindle's clock restarts years in the past.
time_is_set() { [ "$(date +%Y)" -ge 2026 ]; }
sync_time() {
	tried=$(date +%Y%j)
	[ "${AUTO_SYNC:-1}" = 1 ] || return 1
	sh "$EXT/bin/synctime.sh"; r=$?
	tried=$(date +%Y%j)
	[ $r -eq 0 ] && synced=$(date +%s)
	log "time sync rc=$r"
	return $r
}

synced=0
if [ "${AUTO_SYNC:-1}" = 1 ]; then
	eips -c >/dev/null 2>&1
	eips 8 18 "Setting the time over Wi-Fi..." >/dev/null 2>&1
	sync_time
fi

# Never show a wrong time as if it were right: ask for help and keep trying.
n=0
while ! time_is_set; do
	if [ $(( n % 60 )) -eq 0 ]; then
		[ $n -gt 0 ] && sync_time && continue
		eips -c >/dev/null 2>&1; sleep 1
		eips 2 12 "This clock needs to know the time." >/dev/null 2>&1
		eips 2 15 "Join Wi-Fi: Menu > Settings > Wi-Fi" >/dev/null 2>&1
		eips 2 17 "then open KUAL > Literary Clock > Start" >/dev/null 2>&1
		eips 2 20 "Or set it by hand:" >/dev/null 2>&1
		eips 2 22 "KUAL > Literary Clock > Set time" >/dev/null 2>&1
		lipc-set-prop com.lab126.powerd preventScreenSaver 1 >/dev/null 2>&1
	fi
	sleep 10
	n=$(( n + 1 ))
done

# pick N PREV: a random number from 1 to N that is not PREV (unless N is 1).
# The process id in the seed keeps two Kindles from showing the same sequence.
pick() {
	awk -v n="$1" -v prev="$2" -v seed="$(( $(date +%s) % 1000000 * 7 + $$ * 7919 ))" 'BEGIN {
		srand(seed); rand()
		if (n < 2) { print 1; exit }
		if (prev < 1 || prev > n) { print int(rand() * n) + 1; exit }
		i = int(rand() * (n - 1)) + 1
		if (i >= prev) i++
		print i
	}'
}

last=""
count=0
while true; do
	# Correct any drift about once a week, in the small hours. Try again the next
	# night if it fails.
	if [ "${AUTO_SYNC:-1}" = 1 ] && [ "$(date +%H)" = 04 ] && [ "$tried" != "$(date +%Y%j)" ] && [ $(( $(date +%s) - synced )) -ge 604800 ]; then
		sync_time
		count=0
	fi
	now=$(date +%H%M)
	if [ "$now" != "$last" ]; then
		# A random quote for this minute, but never the one it showed last time.
		set -- "$IMAGES/${now}"_*.png
		if [ -f "$1" ]; then
			eval "prev=\${prev_$now:-0}"
			idx=$(pick $# $prev)
			eval "prev_$now=$idx"
			eval "img=\${$idx}"
			if [ $(( count % FULL_REFRESH_EVERY )) -eq 0 ]; then
				out=$(eips -f -g "$img" 2>&1); rc=$?
			else
				out=$(eips -g "$img" 2>&1); rc=$?
			fi
			[ $count -lt 3 ] || [ $rc -ne 0 ] && log "$now $(basename "$img") eips rc=$rc $out"
		else
			eips -c >/dev/null 2>&1
			eips 10 20 "$(date +%H:%M)  (no image for $now)" >/dev/null 2>&1
		fi
		count=$(( count + 1 ))
		last=$now
		# Keep the screensaver away even if the Kindle reset it.
		lipc-set-prop com.lab126.powerd preventScreenSaver 1 >/dev/null 2>&1
	fi
	sec=$(date +%S | sed 's/^0//')
	sleep $(( 60 - ${sec:-0} ))
done
