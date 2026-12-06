#!/bin/bash
# The Agent installed afterwards on a Kura that has been running alone, following the release chain's own steps.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
cd /srv/yofc-r343
SETUP=/usr/lib/kura-management-agent/runtime_setup.py
uuid() { cat /proc/sys/kernel/random/uuid; }
echo "== before: Main $(systemctl show -P MainPID kura) kura=$(systemctl is-active kura) snapshots=$(ls /opt/eclipse/kura/user/snapshots | wc -l)"
apt-get install -y -qq "$PWD/agent.deb" > agent-apt.out 2>&1 || { rc=$?; echo "apt rc=$rc"; tail -15 agent-apt.out; }
dpkg -i observer.deb > observer-install.out 2>&1 || echo "observer rc=$?"
dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' kura-management-agent kura-management-nm-observer
systemctl stop kura.service kura-management-agent-v2.service 2>/dev/null || true
init=$(uuid); python3 "$SETUP" initialize --request-id "$init" > agent-initialize.out 2>&1; rc=$?; echo "initialize rc=$rc: $(tail -2 agent-initialize.out | tr '\n' ' ' | cut -c1-300)"
if test "$rc" = 0; then
  printf '%s\n' "$init" > initialization.id
  python3 "$SETUP" authorize-kura-peer --request-id "$(uuid)" > agent-peer.out 2>&1; echo "authorize-kura-peer rc=$?"
  python3 "$SETUP" authorize-enrollment-reader --request-id "$(uuid)" > agent-reader.out 2>&1; echo "authorize-enrollment-reader rc=$?"
  python3 "$SETUP" authorize-kura-remote-switch --request-id "$(uuid)" --initialization-id "$init" > agent-switch.out 2>&1; echo "authorize-kura-remote-switch rc=$?"
  systemctl enable --now kura-management-agent-enrollment.socket kura-management-enrollment-reader.socket 2>&1 | tail -2
  systemctl enable --now kura-management-agent-v2.service 2>&1 | tail -1
  systemctl start kura.service || echo "start kura rc=$?"
fi
for i in $(seq 1 45); do s=$(curl -k -s -o /dev/null -w '%{http_code}' --max-time 2 https://127.0.0.1/ || true); test "$s" = 302 -o "$s" = 200 && break; sleep 2; done
echo "after: https=$s kura=$(systemctl is-active kura) agent=$(systemctl is-active kura-management-agent-v2) Main=$(systemctl show -P MainPID kura)"
echo "audit rows: $(dpkg --audit | grep -c . || true)"
python3 -B - <<'PY'
import json, socket, struct, uuid
CONTROL = "/run/kura-management-agent-runtime/control.sock"
def call(method, params=None):
    request = dict(version=1, kind="request", requestId=str(uuid.uuid4()), method=method, params=params)
    payload = json.dumps(request).encode()
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(30); peer.connect(CONTROL); peer.sendall(struct.pack(">I", len(payload)) + payload)
        with peer.makefile("rb") as stream:
            size, = struct.unpack(">I", stream.read(4)); reply = json.loads(stream.read(size))
    return {k: reply[k] for k in ("result", "error") if k in reply}
for m in ("agent.status", "remote.status"):
    try: print(m, json.dumps(call(m))[:400])
    except Exception as e: print(m, "unavailable:", e)
PY
journalctl -b --no-pager -u kura-management-agent-v2.service | tail -6 | cut -c1-230
journalctl -b --no-pager -u kura.service | grep -iE "refus|error|fail" | tail -6 | cut -c1-230
