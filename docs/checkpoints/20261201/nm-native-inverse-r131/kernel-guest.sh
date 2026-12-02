#!/bin/bash
set -euo pipefail
umask 077
base=/srv/yofc-r130/r131
bash "$base/identity.sh" "$1"
cd "$base/$2"
test "$(stat -c '%u:%a' .)" = 0:700
sha256sum --strict -c files.sha256
test "$(systemctl show -P MainPID kura.service)" = 0
test "$(systemctl show -P ActiveState NetworkManager.service)" = active
out=nm::handover::native::lineage::retired::kernel::retired_inverse_kernel_readback
./nm-linux-test --list --format terse | grep -Fx "$out: test"
before=$(readlink /proc/1/ns/net)
test "$before" = "$(readlink /proc/self/ns/net)"
nft -j -p -a list ruleset > gateway-before.json
python3 -I -B /opt/eclipse/kura/libexec/addons/networking/kura_firewall_boot.py shared-model >networking-model.json
rc=0
unshare --net /bin/bash -se -- "$PWD" "$before" "$out" <<'NS' || rc=$?
set -eu
test "$(readlink /proc/self/ns/net)" != "$2" && test "$(readlink /proc/1/ns/net)" = "$2"
cd "$1"
export YOFC_RETIRED_INVERSE_FIXTURE="$PWD"
ip -j link >namespace-links.json
nft -j -p -a list ruleset >namespace-before.json
rc=0
/usr/sbin/runuser --user root --group kura-management -- env YOFC_RETIRED_INVERSE_FIXTURE="$PWD" ./nm-linux-test --exact "$3" --ignored --nocapture --test-threads=1 > namespace-test.log 2>&1 || rc=$?
echo "$rc" > namespace-test.exit
nft -j -p -a list ruleset >namespace-after.json
exit "$rc"
NS
nft -j -p -a list ruleset > gateway-after.json
python3 - <<'PY'
import json
from pathlib import Path
def traffic_counter(row):
    if isinstance(row,dict):
        if set(row)=={'counter'} and isinstance(row['counter'],dict) and set(row['counter'])=={'packets','bytes'}:
            return {'counter':{'packets':0,'bytes':0}}
        return {k:traffic_counter(v) for k,v in row.items()}
    if isinstance(row,list): return [traffic_counter(v) for v in row]
    return row
before, after=[traffic_counter(json.loads(Path('gateway-'+s+'.json').read_text())) for s in ('before','after')]
assert before==after
print('Original gateway namespace declarations, rules and handles unchanged')
PY
cat namespace-test.log
for name in seed-dispatch inverse-dispatch result; do
    if test -s "$name.json"; then cat "$name.json"; echo; fi
done
exit "$rc"
