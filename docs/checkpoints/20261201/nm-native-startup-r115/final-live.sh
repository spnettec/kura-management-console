#!/bin/bash
set -euo pipefail
test "$(hostname)" = yofc-nm-native-startup-r115-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r115
test -z "$(dpkg --audit)"
test -z "$(dpkg --verify kura-management-agent kura-management-nm-observer)"
systemctl show kura.service kura-management-agent-v2.service NetworkManager.service --property=Id,MainPID,ActiveState,SubState,Result,ExecMainStatus
main=$(systemctl show -P MainPID kura.service)
if test "$main" -gt 0; then
    test "$(basename "$(readlink /proc/"$main"/exe)")" = java
    test "$(readlink /proc/"$main"/fd/9)" = /run/kura-key-service/writers/lease.lock
    tr '\0' '\n' </proc/"$main"/cmdline | grep -Fx '@/etc/kura-startup/nm-owner.jvm.args'
    printf 'Current Core Main %s holds the installed writer lease\n' "$main"
fi
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
if test "$agent" -gt 0; then
    awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
    sha256sum "/proc/$agent/exe"
fi
busctl --system get-property org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager Checkpoints
ip -j route show dev "$(cat primary)" | cmp - evidence/primary-pre-config.json
printf 'Original primary route exact\n'
if nmcli -g connection.uuid connection show r115-paired-source 2>/dev/null; then
    nmcli -g ipv4.addresses connection show r115-paired-source
    nmcli -g IP4.ADDRESS device show "$(cat secondary)"
fi
printf 'Installed boot and evidence identities\n'
stat -c 'System Root %d:%i' /
if test -d /var/lib/kura-management-nm-writer; then stat -c 'Writer Root %d:%i %u:%g:%a' /var/lib/kura-management-nm-writer; fi
if test -f operation.id; then
  printf 'Original handover id %s\n' "$(cat operation.id)"
  python3 -B - <<'PY'
import json
import subprocess
from pathlib import Path
parent = json.loads(Path("prepare.raw").read_text())["result"]
op = Path("operation.id").read_text().strip()
assert parent["operationId"] == op
command = ["/usr/sbin/runuser","--user","root","--group","kura-management","--",
           "/usr/bin/yofc-management-agent","native-nm-startup",op,"original"]
reply = subprocess.run(command,input=json.dumps({"confirmationToken":parent["confirmationToken"]}),
                       text=True,capture_output=True,timeout=20,check=False)
print("Original readback exit", reply.returncode)
if reply.returncode == 0:
    value = json.loads(reply.stdout)
    print("Original handover", value.get("state"), "startup child", value.get("startup",{}).get("state"),
          "transfer", value.get("nativeTransfer",{}).get("state"),
          "initialization", value.get("initialization",{}).get("state"))
else:
    print(reply.stderr.splitlines()[0][:240])
PY
fi
dpkg-query -W -f '${Package}\t${Version}\t${db:Status-Status}\n' kura-management-agent kura-management-nm-observer kura-core kura-networking network-manager openjdk-21-jre-headless
sha256sum /usr/bin/yofc-management-agent /opt/eclipse/kura/bin/gen_config_ini.sh \
   /usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar \
   /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar \
   /usr/share/kura-management-agent/kura-nm-startup.conf \
   /etc/systemd/system/kura.service.d/60-kura-nm-startup.conf
