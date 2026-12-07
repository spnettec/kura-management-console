#!/bin/bash
# R376 guest: what the firewall and NAT publication did in this container life, plus the worker's own side.
set -uo pipefail
cd /srv/yofc-r376
label=$1
start=$(cat "$PWD/kura-log-lines" 2>/dev/null || echo 0)
total=$(wc -l < /var/log/kura.log)
new=$(tail -n +"$((start + 1))" /var/log/kura.log)
echo "kura.log lines $start -> $total (label $label)"
echo "--- publication failures among the new kura.log lines: $(printf '%s\n' "$new" | grep -c 'Incomplete firewall publication response\|Failed to apply firewall configuration\|Failed to set Firewall Flooding\|Failed to apply network configuration\|Failed to replace all NAT')"
echo "--- publication completions among the new kura.log lines: $(printf '%s\n' "$new" | grep -c 'Activating FirewallConfigurationService... Done\|Updating firewall configuration... Done\|Update NetworkConfigurationService... Done')"
echo "--- refused reasons among the new kura.log lines:"; printf '%s\n' "$new" | grep -o 'Kura firewall publication refused: [A-Z_]*\|refused: [A-Z_]*' | sort | uniq -c
echo "--- worker journal lines (unit kura-firewall-publish@*.service, whole journal): $(journalctl --no-pager -o short-precise _SYSTEMD_UNIT='kura-firewall-publish@*.service' 2>/dev/null | wc -l)"
journalctl --no-pager -o short-precise _SYSTEMD_UNIT='kura-firewall-publish@*.service' 2>/dev/null | cut -c1-230 | tail -12
echo "--- firewall units: $(systemctl list-units 'kura-firewall*' --all --no-legend --no-pager | awk '{print $1"="$3"/"$4}' | paste -sd' ')"
echo "--- failed units: $(systemctl --failed --no-legend --no-pager | wc -l)"
echo "--- effective rules: nft lines $(nft list ruleset 2>/dev/null | wc -l); iptables filter lines $(iptables -S 2>/dev/null | wc -l); nat lines $(iptables -t nat -S 2>/dev/null | wc -l)"
echo 'journal probe' | systemd-cat -t r376-probe
sleep 1
echo "--- journal positive control: $(journalctl --no-pager -o cat -t r376-probe 2>/dev/null | grep -c 'journal probe') probe line(s) readable"
echo "$total" > "$PWD/kura-log-lines"
