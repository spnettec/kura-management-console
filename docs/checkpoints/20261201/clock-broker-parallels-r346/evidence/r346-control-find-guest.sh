#!/bin/bash
# Match the VM's MAC (12 hex digits) to an address in the host ARP table on the Parallels shared network.
want=$(tr 'A-F' 'a-f' < "$1"); found=
for attempt in $(seq 1 40); do
  { for n in $(seq 1 254); do ping -c1 -W300 -q 10.211.55.$n >/dev/null 2>&1 & done; wait; } 2>/dev/null
  sleep 2
  found=$(arp -an | awk '{print $2, $4}' | python3 -c "
import re, sys
want = '$want'
for line in sys.stdin:
    m = re.match(r'\((10\.211\.55\.\d+)\) ([0-9a-f:]+)$', line.strip())
    if m and ''.join('%02x' % int(x, 16) for x in m.group(2).split(':')) == want:
        print(m.group(1)); break")
  test -n "$found" && break
done
test -n "$found" || { echo "guest MAC $want not found in the ARP table" >&2; exit 1; }
echo "$found"
