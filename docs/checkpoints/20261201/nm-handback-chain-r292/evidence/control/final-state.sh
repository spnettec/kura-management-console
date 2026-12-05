set -uo pipefail
cd /srv/yofc-r292
cat /proc/sys/kernel/random/boot_id
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-core kura-networking kura-management-agent kura-management-nm-observer
test -z "$(dpkg --audit)" && echo audit-clean
sha256sum /etc/machine-id; stat -c 'Root %d:%i' /; stat -c 'Writer Root %d:%i' /var/lib/kura-management-nm-writer
p=$(systemctl show -P MainPID kura.service)
echo "Main $p uid $(awk '/^Uid:/{print $2}' /proc/$p/status) nnp $(awk '/^NoNewPrivs:/{print $2}' /proc/$p/status) lease $(readlink /proc/$p/fd/9)"
systemctl show kura.service kura-management-agent-v2.service NetworkManager.service kura-dhcp.service named.service kura-management-nm-firewall-boot.service -p Id -p ActiveState -p MainPID -p InvocationID | paste -sd' ' | sed 's/Id=/\nId=/g'
echo "refused=$(journalctl -b --no-pager | grep -c 'startup refused') handover-refused=$(journalctl -b --no-pager | grep -c 'handover request refused') dhcp-refused=$(journalctl -b --no-pager | grep -c 'DHCP configuration refused')"
journalctl -b --no-pager | grep 'handover request refused' | cut -c1-260
echo "yofc_nm tables: $(nft list tables | grep -c yofc_nm)"; nft list chain inet yofc_nm postrouting 2>/dev/null | head -5
nmcli -g GENERAL.CON-UUID,IP4.ADDRESS device show y289edit; echo "activated profiles: $(nmcli -t -f NAME,DEVICE,STATE con show | grep -c ':activated$')"
curl -ksS --max-time 5 -o /dev/null -w 'https=%{http_code}\n' https://127.0.0.1/
ls /etc/kura/*-owner-agent; cat /etc/kura/network-owner-agent; echo; ls /var/lib/kura-management-nm-writer/nm-owner-history/*/complete.json
ls /opt/eclipse/kura/user/snapshots; sha256sum /opt/eclipse/kura/user/snapshots/snapshot_1796440393819.xml
grep -c dd9d53c2 /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_key_store.py /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_reboot_broker.py
cat /sys/fs/cgroup/system.slice/kura.service/cgroup.procs | wc -l
