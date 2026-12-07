# R374 guest: unit states of this boot.
set -uo pipefail
for u in kura.service kura-firewall-publish.socket kura-firewall-tables.socket kura-management-nm-firewall-boot.service NetworkManager.service; do
    printf '%s: %s\n' "$u" "$(systemctl show "$u" -p ActiveState -p SubState -p Result -p NRestarts -p ActiveEnterTimestamp -p ExecMainStartTimestamp --value | paste -sd' ')"
done
systemctl list-units 'kura-firewall*' --all --no-legend --no-pager | cut -c1-150
echo "kura.log first line: $(head -1 /var/log/kura.log | cut -c1-24) ; lines: $(wc -l < /var/log/kura.log)"
