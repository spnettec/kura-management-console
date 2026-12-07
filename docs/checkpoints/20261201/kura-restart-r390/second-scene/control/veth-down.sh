#!/bin/bash
# R390b guest: remove the pair made by veth-up.sh.
set -euo pipefail
if=test-r390b; ns=r390b-peer
ip link del "$if"; ip netns del "$ns"
echo "$(date '+%H:%M:%S.%N') link $if down; pair left: $(ip -br link | grep -c "$if"); kura: $(systemctl show -p InvocationID -p NRestarts -p MainPID kura | paste -sd' ')"
