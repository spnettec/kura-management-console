#!/bin/sh
set -eu
IFS=' ' read -r method route protocol
while IFS= read -r header; do
    test "$header" = "$(printf '\r')" && break
    test -z "$header" && break
done
test "$method" = GET
case "$route" in
    /) file=/data/index.html ;;
    /original) file=/data/original ;;
    /start-history) file=/data/start-history ;;
    *) printf 'HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\n\r\n'; exit 0 ;;
esac
size=$(wc -c < "$file")
printf 'HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %s\r\nConnection: close\r\n\r\n' "$size"
cat "$file"
