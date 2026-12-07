#!/bin/bash
# R390b guest: the gateway end of a veth pair and a peer in another network namespace come up and stay (no probes);
# veth-down.sh removes them. The same addresses as veth.sh.
set -euo pipefail
if=test-r390b; ns=r390b-peer
test ! -e "/sys/class/net/$if"
ip netns add "$ns"
ip link add "$if" type veth peer name peer netns "$ns"
ip -n "$ns" link set lo up; ip -n "$ns" link set peer up; ip -n "$ns" addr add 192.0.2.2/24 dev peer
ip link set "$if" up; ip addr add 192.0.2.1/24 dev "$if"
echo "$(date '+%H:%M:%S.%N') link $if up; kura: $(systemctl show -p InvocationID -p NRestarts -p MainPID kura | paste -sd' ')"
