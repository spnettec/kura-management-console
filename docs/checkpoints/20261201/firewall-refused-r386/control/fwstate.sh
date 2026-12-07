#!/bin/bash
# R380 guest reading: what the boot restore did in this boot, what the kernel filters now and what the Root
# disposition reports. Read-only.
set -uo pipefail
echo "boot $(cat /proc/sys/kernel/random/boot_id) $(stat -c 'Root %d:%i' /) kura $(systemctl is-active kura) agent $(systemctl is-active kura-management-agent-v2)"
echo "--- kernel policies (ip6tables): $(ip6tables -S | paste -sd' ')"
systemctl show -p Result -p ExecMainStatus -p ExecMainStartTimestamp kura-management-nm-firewall-boot.service | paste -sd' '
journalctl -b --no-pager -o short-precise _SYSTEMD_UNIT=kura-management-nm-firewall-boot.service 2>/dev/null | grep -v "Starting\|Started\|Deactivated\|Finished\|Consumed\|Succeeded" | cut -c1-300 | tail -8
for d in /var/lib/kura-legacy-firewall/boot-restore /var/lib/kura-legacy-firewall/boot-restore/dispositions; do
  echo "--- $d:"
  ls -la --time-style=+%H:%M:%S "$d" 2>&1 | tail -n +2 | awk '{print $1, $3, $6, $7}' | tail -16
done
echo "--- refused.json:"
if test -e /var/lib/kura-legacy-firewall/boot-restore/refused.json; then cut -c1-2500 /var/lib/kura-legacy-firewall/boot-restore/refused.json; else echo none; fi
p=/var/lib/kura-legacy-firewall/publication
echo "--- publication: $(ls "$p" 2>/dev/null | wc -l) files; by kind: $(ls "$p" 2>/dev/null | sed 's/.*\.//' | sort | uniq -c | awk '{print $2"="$1}' | paste -sd' ')"
h=/var/lib/kura-legacy-firewall/publication-history
if test -d "$h"; then echo "--- publication-history (archived by Root dispositions): $(ls "$h" | wc -l) archive(s)"; for d in "$h"/*/; do echo "archive $(basename "$d"): $(ls "$d" | wc -l) files; $(cut -c1-520 "$d/adoption.json" 2>/dev/null)"; done; else echo "--- publication-history: none"; fi
for a in "$p"/*.adopt; do test -e "$a" && echo "UNEXPECTED adopt file in the publication directory: $(basename "$a")"; done
echo "--- kernel: iptables filter $(iptables -S 2>/dev/null | wc -l) lines (jumps to kura chains $(iptables -S 2>/dev/null | grep -c -- '-kura')); ip6tables filter $(ip6tables -S 2>/dev/null | wc -l) lines; nat $(iptables -t nat -S 2>/dev/null | wc -l) lines; nft $(nft list ruleset 2>/dev/null | wc -l) lines"
echo "[iptables -S]"; iptables -S 2>/dev/null | cut -c1-200 | head -60
echo "[ip6tables -S]"; ip6tables -S 2>/dev/null | cut -c1-200 | head -40
echo "--- disposition status (Root):"
out=$(/opt/eclipse/kura/bin/firewall --disposition status 2>&1); rc=$?
echo "exit $rc"; echo "$out" | cut -c1-7000
