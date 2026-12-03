#!/bin/sh
set -eu
test -n "$R206_ID"
test -n "$R206_VALUE"
mkdir -p /data
if test -e /data/original; then
    test "$(cat /data/original)" = "$R206_ID"
else
    printf '%s\n' "$R206_ID" > /data/original
fi
printf '%s\n' "$R206_VALUE" > /data/index.html
printf '%s %s\n' "$R206_ID" "$R206_VALUE" >> /data/start-history
exec /bin/busybox nc -lk -p 18086 -e /usr/local/bin/r206-http-handler.sh
