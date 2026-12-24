#!/bin/sh
# Set the clock from the internet: turn Wi-Fi on, read the time from the "Date:" line
# every web server sends, turn Wi-Fi off again. Exit 0 if the time was set.
# Needs the Kindle to have joined a Wi-Fi network once (Menu > Settings > Wi-Fi).
# Plain sh only: this shell has no `command`, nohup or timeout.
LOG=/mnt/us/literaryclock/sync.log
TMP=/var/tmp/literaryclock.http
HOSTS="www.google.com www.cloudflare.com example.com"
log() { echo "$(date -u '+%Y-%m-%d %H:%M:%S') UTC  $*" >>"$LOG"; }

# Keep the log small.
[ -f "$LOG" ] && [ "$(wc -l <"$LOG")" -gt 300 ] && : >"$LOG"

# Run a fetch, giving up after 15 seconds.
limited() {
	"$@" >"$TMP" 2>&1 </dev/null &
	p=$!; n=0
	while [ $n -lt 15 ] && kill -0 $p 2>/dev/null; do sleep 1; n=$(( n + 1 )); done
	kill $p 2>/dev/null; wait $p 2>/dev/null
}
raw() { printf 'HEAD / HTTP/1.0\r\nHost: %s\r\n\r\n' "$1" | nc "$1" 80; }

# "Date: Thu, 24 Dec 2026 19:25:07 GMT" -> "122419252026.07"
http_date() {
	set -- $(tr -d '\r' <"$TMP" | grep -i 'date: *[a-z]*, [0-9]' | head -n 1 | sed 's/.*[Dd]ate: *//')
	case $3 in
		Jan) mo=01;; Feb) mo=02;; Mar) mo=03;; Apr) mo=04;; May) mo=05;; Jun) mo=06;;
		Jul) mo=07;; Aug) mo=08;; Sep) mo=09;; Oct) mo=10;; Nov) mo=11;; Dec) mo=12;; *) return 1;;
	esac
	case $4 in 202[6-9]|20[3-9][0-9]) ;; *) return 1;; esac
	case $5 in [0-2][0-9]:[0-5][0-9]:[0-6][0-9]) ;; *) return 1;; esac
	hh=${5%%:*}; ss=${5##*:}; mm=${5#*:}; mm=${mm%:*}
	# MMDDhhmmYYYY.ss: the only format the Kindle's date -s accepts.
	echo "$mo$2$hh$mm$4.$ss"
}

log "sync start, wifi was $(lipc-get-prop com.lab126.cmd wirelessEnable 2>&1)"
lipc-set-prop com.lab126.cmd wirelessEnable 1 >>"$LOG" 2>&1

# Allow up to about a minute to join the network.
n=0; state=""
while [ $n -lt 30 ]; do
	state=$(lipc-get-prop com.lab126.wifid cmState 2>&1)
	[ "$state" = CONNECTED ] && break
	sleep 2; n=$(( n + 1 ))
done
log "wifi state $state after $(( n * 2 ))s"

rc=1
if [ "$state" = CONNECTED ]; then
	for host in $HOSTS; do
		for how in curl wget raw; do
			case $how in
				curl) limited curl -s -I -m 12 "http://$host/";;
				wget) limited wget -S -O /dev/null "http://$host/";;
				raw) limited raw "$host";;
			esac
			t=$(http_date) || { log "$how $host: no time ($(head -n 1 "$TMP" | cut -c1-80))"; continue; }
			old=$(date -u '+%Y-%m-%d %H:%M:%S')
			if date -u -s "$t" >/dev/null 2>>"$LOG"; then
				hwclock -u -w >>"$LOG" 2>&1
				log "$how $host: set $t (was $old)"
				rc=0
				break 2
			fi
			log "date would not accept $t"
		done
	done
fi

lipc-set-prop com.lab126.cmd wirelessEnable 0 >>"$LOG" 2>&1
rm -f "$TMP"
log "sync done rc=$rc"
exit $rc
