set -euo pipefail
umask 077
cd /srv/yofc-r277/r302
test "$(stat -c %d:%i /)" = "$(cat ../root)"
init=5ee8ba4b-c005-4623-80fa-9e30566b7a47
python3 -c "import json,sys; assert json.load(open('/var/lib/kura-management-agent-admin/initialization.json'))['operationId']==sys.argv[1]" "$init"
test ! -e /var/lib/kura-management-agent-admin/.source-update-pending.json
cp kura-management-agent_0.1.0~r289.017f799-1_arm64.deb agent.deb; chmod 0600 agent.deb; chown root:root agent.deb
test "$(stat -c %u:%g:%a:%h agent.deb)" = 0:0:600:1
version=$(dpkg-deb -f agent.deb Version); old=$(dpkg-query -W -f '${Version}' kura-management-agent)
dpkg --compare-versions "$version" gt "$old"; echo "upgrade $old -> $version"
systemctl stop kura.service; test "$(systemctl show -P MainPID kura.service)" = 0; echo "kura stopped for the retained Agent upgrade (same Root)"
cat /proc/sys/kernel/random/uuid > maintenance.id; id=$(cat maintenance.id)
sha=$(sha256sum agent.deb | cut -d' ' -f 1); echo "package sha256 $sha"
kura_before=$(systemctl show -P MainPID kura.service); echo "kura Main before $kura_before"
systemctl stop kura-management-agent-v2.service kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket
printf 'Original initialization %s, maintenance %s, approved version %s\n' "$init" "$id" "$version"
/usr/sbin/kura-agent-setup prepare-material-kura-source-update --initialization-id "$init" --request-id "$id" --package "$PWD/agent.deb" --sha256 "$sha" > prepare-update.json
python3 -B -c 'import json; from pathlib import Path; r=json.loads(Path("prepare-update.json").read_text()); assert r["state"]=="UNKNOWN" and r["requestId"]==Path("maintenance.id").read_text().strip(); print("Maintenance prepared", r["requestId"])'
DEBIAN_FRONTEND=noninteractive dpkg -i ./agent.deb > dpkg-agent-retained.out 2>&1; echo "dpkg rc=$?"; tail -4 dpkg-agent-retained.out | cut -c1-160
test -z "$(dpkg --audit)"
/usr/sbin/kura-agent-setup source-update-status --initialization-id "$init" --request-id "$id" > update-status.json
python3 -B -c 'import json; from pathlib import Path; r=json.loads(Path("update-status.json").read_text()); assert r["state"]=="APPLIED" and r["requestId"]==Path("maintenance.id").read_text().strip() and r["unitStarted"] is False; print("Maintenance",r["state"],"unitStarted",r["unitStarted"])'
test "$version" = "$(dpkg-query -W -f '${Version}' kura-management-agent)"
echo "installed kura-management-agent $(dpkg-query -W -f '${Version}' kura-management-agent)"
systemctl start kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket kura-management-agent-v2.service
sleep 6
echo "agent $(systemctl is-active kura-management-agent-v2) pid $(systemctl show -P MainPID kura-management-agent-v2) sockets $(systemctl is-active kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket | paste -sd,)"
systemctl start kura.service; for i in $(seq 1 60); do st=$(curl -k -s -o /dev/null -w "%{http_code}" --max-time 2 https://127.0.0.1/ || true); test "$st" = 302 -o "$st" = 200 && break; sleep 2; done
echo "kura restarted after the Agent upgrade: gwt https $st Main $(systemctl show -P MainPID kura.service) state $(systemctl is-active kura) audit=$(dpkg --audit | wc -l)"
sha256sum /usr/bin/yofc-management-agent | cut -c1-80
