set -euo pipefail
cd /srv/yofc-r289
test "$(cat /proc/sys/kernel/random/boot_id)" = efdadffb-055b-49c1-894c-a5cca4ce5d29
sha256sum --strict -c core-r291.sha256
dpkg --compare-versions "$(dpkg-deb -f core-r291.deb Version)" gt "$(dpkg-query -W -f='${Version}' kura-core)"; echo upgrade-order-ok
test -z "$(dpkg --audit)"; echo audit-clean-before
echo "pre: kura $(systemctl show -P ActiveState,MainPID kura.service | paste -sd,) firewall-boot $(systemctl is-active kura-management-nm-firewall-boot.service) agent $(systemctl is-active kura-management-agent-v2.service)"
sha256sum /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_key_store.py /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_reboot_broker.py /opt/eclipse/kura/libexec/key-backup/manifest.json | sed 's#/opt/eclipse/kura#HK#'
test "$(systemctl show -P MainPID kura)" = 0
dpkg -i core-r291.deb 2>&1 | grep -vE "^(Reading|\(Reading)" | tail -8
test -z "$(dpkg --audit)"; echo audit-clean-after
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-core
systemctl daemon-reload
echo "post: kura $(systemctl show -P ActiveState,MainPID kura.service | paste -sd,) firewall-boot $(systemctl is-active kura-management-nm-firewall-boot.service) agent $(systemctl is-active kura-management-agent-v2.service) writer $(systemctl is-active kura-management-nm-writer.socket) observer $(systemctl is-active kura-management-nm-observer.socket)"
sha256sum /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_key_store.py /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_reboot_broker.py /opt/eclipse/kura/libexec/key-backup/manifest.json | sed 's#/opt/eclipse/kura#HK#'
grep -c dd9d53c293cc833747dd454188c47e9b0f10a4eca0eb8ebc23c0025a6532a2bf /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_key_store.py /opt/eclipse/kura_6.0.0-SNAPSHOT_linux/bin/kura_reboot_broker.py
ls -la /etc/kura/ /etc/kura/credentials/; ls /var/lib/kura-management-nm-writer/ /var/lib/kura-management-nm-writer/nm-ownership | head -30
systemctl show kura.service -P DropInPaths,NeedDaemonReload
systemctl list-units --failed --no-legend || true
