#!/bin/bash
set -euo pipefail
umask 077
test "$(hostname)" = yofc-nm-native-cold-r122-20261202
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
cd /srv/yofc-r122
root=/var/lib/kura-management-nm-writer/firewall
test "$(stat -c '%d:%i' "$root/..")" = "$2"
test ! -e "$root/networking-baseline/pending.json"
test ! -e "$root/boot-restore/pending.json"
proof="evidence/repeat-$1"
install -d -m700 "$proof"
for file in "$root/networking-baseline/$1.receipt.json" "$root/boot-restore/$1.receipt.json" "$root/boot-restore/$1.rebind.json"; do
    test -s "$file"
done
sha256sum "$root/networking-baseline/$1.receipt.json" "$root/boot-restore/$1.receipt.json" "$root/boot-restore/$1.rebind.json" >"$proof/receipts.sha256"
python3 -B netfilter-witness.py | tee "$proof/before.json"
action=(/usr/sbin/runuser --user root --group kura-management -- /usr/bin/yofc-management-agent native-nm-firewall-boot)
"${action[@]}" publish-networking-baseline | tee "$proof/publisher.json"
"${action[@]}" restore | tee "$proof/restore.json"
python3 -B netfilter-witness.py | tee "$proof/after.json"
sha256sum -c "$proof/receipts.sha256"
python3 -B - "$proof" <<'PY'
import json
from pathlib import Path
import sys
p = Path(sys.argv[1])
before, after = [json.loads((p / f"{phase}.json").read_text()) for phase in ("before", "after")]
assert json.loads((p / "publisher.json").read_text())["state"] == "NO_PUBLICATION_REQUIRED"
assert json.loads((p / "restore.json").read_text())["state"] == "ALREADY_REBOUND"
raw_equal = before.pop("rawSha256") == after.pop("rawSha256")
assert before == after, (before, after)
assert before["rows"] == {"table": 6, "chain": 58, "rule": 157}, before["rows"]
print(json.dumps({"rawJsonByteMatch": raw_equal, "normalizedAndNativeMatch": True,
                  "generation": before["generation"], "receiptsUnchanged": True}))
PY
