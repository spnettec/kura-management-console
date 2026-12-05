#!/bin/sh
set -eu
case "$1" in
    deconfig) exit 0 ;;
    bound|renew) ;;
    *) exit 1 ;;
esac
test "$interface" = wire4
test "$(readlink /proc/self/ns/net)" = "$R297_CLIENT_NS"
test "$serverid" = 192.0.2.1
test "$dns" = 192.0.2.1
test "$router" = 192.0.2.1
test "$subnet" = 255.255.255.0
test "$lease" = 3600
case "$ip" in
    192.0.2.10[0-5]|192.0.2.11[0-5]) ;;
    *) exit 1 ;;
esac
ip addr replace "$ip/24" dev "$interface"
printf 'DHCPACK IP=%s DNS=%s Router=%s NetworkMask=%s Lease=%s Server=%s\n' "$ip" "$dns" "$router" "$subnet" "$lease" "$serverid" >> "$R297_RESULT"
