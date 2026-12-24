#!/bin/sh
# Write what the clock depends on to literaryclock/diag.txt on the Kindle drive.
EXT=/mnt/us/extensions/literaryclock
OUT=/mnt/us/literaryclock/diag.txt
. "$EXT/clock.conf"
{
	echo "== $(date -u) UTC"
	echo "uname: $(uname -a)"
	echo "id: $(id)"
	echo "shell: $0  pid $$  ppid $PPID"
	for c in eips lipc-set-prop lipc-get-prop date sleep awk; do echo "which $c: $(which $c || echo MISSING)"; done
	echo "version: $(cat /etc/prettyversion.txt 2>/dev/null || cat /etc/version.txt 2>/dev/null)"
	echo "TZ test: $(TZ=$TZ date)"
	echo "preventScreenSaver: $(lipc-get-prop com.lab126.powerd preventScreenSaver 2>&1)"
	echo "powerd state: $(lipc-get-prop com.lab126.powerd state 2>&1)"
	echo "images: $(ls "$IMAGES" | wc -l)"
	echo "--- eips help"
	eips 2>&1 | head -30
	echo "--- running clock processes"
	ps | grep -i literaryclock | grep -v grep
	echo "--- test draw in 4s"
} >"$OUT" 2>&1
(
	sleep 4
	img=$(ls "$IMAGES"/1502_*.png | head -1)
	{
		echo "eips -f -g $img:"; eips -f -g "$img" 2>&1; echo "rc=$?"
	} >>"$OUT" 2>&1
	sleep 8
	{
		echo "eips -g $img:"; eips -g "$img" 2>&1; echo "rc=$?"
		echo "== done $(date -u)"
	} >>"$OUT" 2>&1
) </dev/null >/dev/null 2>&1 &
