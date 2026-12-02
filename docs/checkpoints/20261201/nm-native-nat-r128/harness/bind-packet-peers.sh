#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r128-20261202
cd /srv/yofc-r128
test "$(wc -l < links.tsv)" -eq 3
test -z "$(ip netns list)"
networkctl reload
command -v tc
for role in lan wan-a wan-b; do
    ns="r128-$role"
    native=$(awk -v role="$role" '$1==role{print $2}' links.tsv)
    test -n "$native" && test "$(cat /sys/class/net/"$native"/address)" = "$(awk -v role="$role" '$1==role{print $3}' links.tsv)"
    wire="wire-$role"
    ! ip link show dev "$wire" >/dev/null 2>&1
    ip netns add "$ns"
    ip link add "$wire" type veth peer name peer netns "$ns"
    ip link set "$wire" up
    ip -n "$ns" link set lo up
    ip -n "$ns" link set peer up
    tc qdisc add dev "$wire" clsact
    tc qdisc add dev "$native" clsact
    tc filter add dev "$wire" ingress protocol all pref 10 matchall skip_hw action mirred ingress redirect dev "$native"
    tc filter add dev "$native" egress protocol all pref 10 matchall skip_hw action mirred egress redirect dev "$wire"
    tc -s filter show dev "$wire" ingress
    tc -s filter show dev "$native" egress
done
ip netns list
