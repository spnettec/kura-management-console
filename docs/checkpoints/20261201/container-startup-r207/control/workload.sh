#!/bin/sh
set -eu
test -n "$R207_ID"
test -n "$R207_VALUE"
mkdir -p /data
if test -e /data/original; then
    test "$(cat /data/original)" = "$R207_ID"
else
    printf '%s\n' "$R207_ID" > /data/original
fi
printf '%s\n' "$R207_VALUE" > /data/index.html
printf '%s %s\n' "$R207_ID" "$R207_VALUE" >> /data/start-history
exec /bin/busybox nc -lk -p 18087 -e /usr/local/bin/r207-http-handler.sh
