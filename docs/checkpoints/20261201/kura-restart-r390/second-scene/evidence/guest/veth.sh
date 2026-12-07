#!/bin/bash
# R390 guest (from R380): is the gateway closed to what it did not ask for and open to what it did? A peer in another network
# namespace (192.0.2.2) and the gateway end of a veth pair (192.0.2.1). The kernel's answer tells dropped from
# reached: 124 = no answer within 6 s. The pair is removed afterwards.
set -uo pipefail
if=test-r390b; ns=r390b-peer
test ! -e "/sys/class/net/$if"
kura_id() { systemctl show -p InvocationID -p ActiveEnterTimestamp -p NRestarts -p MainPID kura | paste -sd' '; }
before=$(systemctl show -p InvocationID --value kura); echo "kura before the link: $(kura_id)"
ip netns add "$ns"
ip link add "$if" type veth peer name peer netns "$ns"
ip -n "$ns" link set lo up; ip -n "$ns" link set peer up; ip -n "$ns" addr add 192.0.2.2/24 dev peer
ip link set "$if" up; ip addr add 192.0.2.1/24 dev "$if"; sleep 2
after=$(systemctl show -p InvocationID --value kura); echo "kura 20 s after the link appeared: $(kura_id)"
test "$after" = "$before" && echo "kura did not restart" || echo "KURA RESTARTED WHEN THE LINK APPEARED"
echo "listeners on the gateway: $(ss -H -ltn | awk '{print $4}' | grep -E ':(22|443|9443)$' | sort | paste -sd' ')"
echo "--- outbound from the gateway (ICMP echo to the peer; the reply belongs to the gateway's own connection):"
ping -c 2 -W 2 192.0.2.2 | tail -2
echo "--- unsolicited inbound TCP from the peer (124 = no answer in 6 s: dropped; anything else = the gateway answered):"
for port in 22 443 9443; do
  start=$(date +%s)
  ip netns exec "$ns" timeout 6 bash -c "exec 3<>/dev/tcp/192.0.2.1/$port" 2>&1 | tail -1
  echo "peer -> gateway tcp/$port: exit ${PIPESTATUS[0]} after $(( $(date +%s) - start )) s"
done
echo "--- unsolicited inbound ICMP echo from the peer:"
ip netns exec "$ns" ping -c 2 -W 2 192.0.2.1 | tail -2
ip link del "$if"; ip netns del "$ns"
echo "pair left: $(ip -br link | grep -c "$if")"
