#!/bin/bash
# Read-back after a relink: component state, the kernel rules the boot produced, and which snapshot the boot loaded.
set -uo pipefail
cd /srv/yofc-r345; label=$1
python3 -B partial.py state "$label"
python3 -B partial.py factory-read; python3 -B partial.py external-read
echo "input-kura ACCEPT rules: $(iptables -S input-kura 2>/dev/null | grep -c -- '-j ACCEPT') ports: $(iptables -S input-kura 2>/dev/null | grep -oE 'dport [0-9]+' | tr '\n' ' ')"
echo "loaded snapshot: $(grep 'Loading init configurations from' /var/log/kura.log | tail -1 | grep -oE 'from: [0-9]+')"
echo "bad snapshots: $(ls /opt/eclipse/kura/user/snapshots | grep -c '\.bad') $(ls /opt/eclipse/kura/user/snapshots | grep '\.bad' | tr '\n' ' ')"
if test "$label" = external-after-relink; then python3 -B partial.py retention; fi
