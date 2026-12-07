#!/bin/bash
# R370 guest: read what the firewall and NAT publication did in the current container life.
set -uo pipefail
cd /srv/yofc-r390
label=$1
start=$(cat "$PWD/kura-log-lines" 2>/dev/null || echo 0)
total=$(wc -l < /var/log/kura.log)
echo "kura.log lines $start -> $total (label $label)"
echo "--- publication failures among the new kura.log lines:"
tail -n +"$((start + 1))" /var/log/kura.log | grep -n "Incomplete firewall publication response\|Failed to apply firewall configuration\|Failed to set Firewall Flooding\|Failed to apply network configuration\|Failed to replace all NAT" | cut -c1-200
echo "--- publication completions among the new kura.log lines: $(tail -n +"$((start + 1))" /var/log/kura.log | grep -c "Activating FirewallConfigurationService... Done\|Updating firewall configuration... Done\|Update NetworkConfigurationService... Done")"
echo "--- refused reasons among the new kura.log lines:"; tail -n +"$((start + 1))" /var/log/kura.log | grep -o "Kura firewall publication refused: [A-Z_]*\|refused: [A-Z_]*" | sort | uniq -c
echo "--- journal of this container life, firewall publication worker and related units:"
journalctl --no-pager -o short-precise 2>/dev/null | grep -i "kura-firewall\|firewall publication\|nm-firewall-boot" | grep -v "Started\|Starting\|Reached\|Finished" | cut -c1-230 | tail -30
echo "--- journal: worker service results (this life):"
journalctl --no-pager -o short-precise _SYSTEMD_UNIT=kura-firewall-publish@*.service 2>/dev/null | grep -i "refused\|failed\|Main process exited\|Failed with result\|Deactivated successfully\|Consumed" | cut -c1-200 | tail -24
echo "--- this container life in the journal:"; journalctl --no-pager -o short-precise 2>/dev/null | grep -i "Closed fallback\|Cannot restore site firewall" | cut -c1-260 | tail -6
echo "--- effective rules: nft lines $(nft list ruleset 2>/dev/null | wc -l); iptables filter lines $(iptables -S 2>/dev/null | wc -l); nat lines $(iptables -t nat -S 2>/dev/null | wc -l)"
iptables -t nat -S 2>/dev/null | head -10
echo "--- units: $(systemctl is-active kura-firewall-publish.socket kura-firewall-tables.socket kura-management-nm-firewall-boot.service NetworkManager 2>&1 | paste -sd' ')"
echo "$total" > "$PWD/kura-log-lines"
