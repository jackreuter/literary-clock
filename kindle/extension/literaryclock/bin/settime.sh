#!/bin/sh
# Set the Kindle's clock by hand, no Wi-Fi needed. Run from the KUAL "Set time" menu:
#   settime.sh hour 14 | minute 25 | month 12 | day 24
# Values are local time in the clock.conf time zone. Choosing a minute also zeroes
# the seconds, so tap it just as that minute starts.
EXT=/mnt/us/extensions/literaryclock
LOG=/mnt/us/literaryclock/settime.log
. "$EXT/clock.conf"
export TZ

Y=$(date +%Y); M=$(date +%m); D=$(date +%d); h=$(date +%H); m=$(date +%M); s=$(date +%S)

# A Kindle that lost its clock is years behind. Start from the day the clock was
# installed, so usually only the hour and minute need choosing.
INSTALLED=$(cat "$EXT/installed.txt" 2>/dev/null)
if [ "$Y" -lt 2026 ]; then
	case $INSTALLED in
		20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]) Y=${INSTALLED%%-*}; D=${INSTALLED##*-}; M=${INSTALLED#*-}; M=${M%-*};;
		*) Y=2026;;
	esac
fi

case $1 in
	month) M=$2;;
	day) D=$2;;
	hour) h=$2;;
	minute) m=$2; s=00;;
	*) echo "usage: settime.sh month|day|hour|minute NN"; exit 1;;
esac

{
	echo "--- $1 $2: $(date) -> $Y-$M-$D $h:$m:$s"
	date -s "$M$D$h$m$Y.$s"	# the only format the Kindle accepts
	# Save to the hardware clock so it survives a restart.
	hwclock -u -w
	echo "now $(date), rc=$?"
} >>"$LOG" 2>&1

eips 1 38 "Clock set to $(date '+%b %d  %H:%M')        " >/dev/null 2>&1
