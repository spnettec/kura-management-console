#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-nat-r124-20261202
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" = "$1"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(stat -c '%d:%i' /)" = 2050:2
cd /srv/yofc-r124
writer=/var/lib/kura-management-nm-writer
test "$(stat -c '%d:%i' "$writer")" = 2050:2884875
test "$(cat operation.id)" = 8bb43147-4c86-47ed-9205-ae7fcf3ca30d
test ! -e "$writer/nm/transaction.json"
sha256sum -c <<'SUMS'
867928ecd8709bfeceafb0ecb07a76b30a00db27f8e80cfbf83757bbb829a5bf  /var/lib/kura-management-nm-writer/nm-ownership/8bb43147-4c86-47ed-9205-ae7fcf3ca30d.lease.json
68c285639e0b64eb791c5e78982f822efcbc2f5c98d7f5dfa1c7fd54f3823738  /var/lib/kura-management-nm-writer/nm/nat-confirmed.json
516d6f24acb8aedc9a3e72cb32435705801498805cdf3728d1a4501018025597  /var/lib/kura-management-nm-writer/nm/history/a5fb502d-13d2-4c91-a2b0-0eb362bce589.receipt.json
abab179f0c4fcb48762bfc00d48a408c45262a0576b90ed5dfb67452a28cb9ae  /var/lib/kura-management-nm-writer/nm/history/052f8f6d-946c-48a8-a3fa-f6a178eda1c9.receipt.json
SUMS
printf 'Cold boot %s on original R124 System Root and writer Root\n' "$boot"
for attempt in $(seq 1 24); do
    if systemctl is-active --quiet NetworkManager.service && systemctl is-active --quiet kura-management-agent-v2.service &&
       test "$(systemctl show -P MainPID kura.service)" -gt 1; then break; fi
    sleep 1
 done
for service in kura-networking-shared-firewall-boot.service kura-management-nm-firewall-boot.service NetworkManager.service kura-management-agent-v2.service kura.service; do
    systemctl show "$service" -p Id -p ActiveState -p SubState -p Result -p MainPID -p ExecCondition -p ExecMainStartTimestampMonotonic -p ExecMainStatus
 done
journalctl -q -b -u kura-networking-shared-firewall-boot.service -u kura-management-nm-firewall-boot.service -u kura.service --no-pager
primary=$(cat primary)
lan=$(cat secondary)
wan=$(cat wan)
for role in lan wan; do
    if test "$role" = lan; then dev=$lan; id=r124-paired-source; else dev=$wan; id=r124-isolated-wan; fi
    printf '%s saved and active UUID and IPv4\n' "$role"
    nmcli -g connection.uuid,ipv4.addresses,connection.autoconnect connection show "$id"
    nmcli -g GENERAL.CON-UUID,IP4.ADDRESS device show "$dev"
 done
printf 'IPv4 forwarding '; cat /proc/sys/net/ipv4/ip_forward
printf 'Legacy NAT rule and active Netfilter tables, from nft directly\n'
nft -j -a -p list ruleset | tee evidence/nat-cold-r125/final-kernel.raw | python3 -c 'import json,sys; rows=json.load(sys.stdin)["nftables"]; print([(r["table"]["family"],r["table"]["name"]) for r in rows if "table" in r]); print({name:sum(name in r for r in rows) for name in ("table","chain","rule")}); print([r["rule"] for r in rows if "rule" in r and r["rule"]["chain"]=="postrouting-kura" and any("masquerade" in e for e in r["rule"]["expr"])])'
monitor=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
for phase in original-networking-baseline original check-core; do
    rc=0
    "${monitor[@]}" "$phase" || rc=$?
    printf '%s exit %s\n' "$phase" "$rc"
 done
main=$(systemctl show -P MainPID kura.service)
if test "$main" -gt 1; then
    printf 'Core executable '; readlink "/proc/$main/exe"
    printf 'Core FD9 '; readlink "/proc/$main/fd/9"
fi
agent=$(systemctl show -P MainPID kura-management-agent-v2.service)
if test "$agent" -gt 1; then
    awk '/^Uid:|^CapEff:|^NoNewPrivs:/' "/proc/$agent/status"
    python3 -B - <<'PY'
from pathlib import Path
source = Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source, 'typed writer helpers', 'exec'))
for method, params in [('agent.status', None), ('remote.status', None),
                       ('network.nm.writer.review', {'handoverOperationId': HANDOVER}),
                       ('network.nm.writer.execute', {'handoverOperationId': HANDOVER, 'command': {'action':'source'}})]:
    outcome = local(method, params)
    selected = {k: value for k, value in outcome.get('result', {}).items()
                if k in ('agentAvailable','kuraAvailable','enabled','ownership','sourceDigest','writeEnabled')}
    print(method, 'error', outcome.get('error'), 'observations', selected, flush=True)
PY
fi
ip -j route show dev "$primary" | cmp - evidence/primary-pre-config.json
printf 'Primary original route exact\n'
test "$(nmcli -g GENERAL.CON-UUID device show "$lan")" = "$(cat lan.profile)"
test "$(nmcli -g GENERAL.CON-UUID device show "$wan")" = "$(cat wan.profile)"
test "$(nmcli -g IP4.ADDRESS device show "$lan")" = 192.0.2.12/24
test "$(nmcli -g IP4.ADDRESS device show "$wan")" = 198.51.100.10/24
if ! nft -j -a -p list table inet yofc_nm > evidence/nat-cold-r125/owned-table.json 2> evidence/nat-cold-r125/owned-table.err; then
    cat evidence/nat-cold-r125/owned-table.err
    printf 'Original archived decision persists; owned automatic NAT is missing in the cold kernel\n'
    exit 25
fi
python3 -B - <<'PY'
import json
from pathlib import Path
previous = json.loads(Path('evidence/nat-live/confirm-settled.json').read_text())['nftables']
current = json.loads(Path('evidence/nat-cold-r125/owned-table.json').read_text())['nftables']
def normalized(rows):
    return [(name,{k:v for k,v in entry.items() if k!='handle'}) for row in rows for name,entry in row.items()
            if name!='metainfo']
assert normalized(previous) == normalized(current)
print('Current kernel contains all semantics of the original owned NAT table', flush=True)
PY
