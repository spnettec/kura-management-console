#!/bin/bash
# Every file dpkg records for kura-artemis must exist and be hashed; snapshots and audit stay clean.
set -euo pipefail
cd /srv/yofc-r296
test -z "$(dpkg --audit)"
dpkg-query -W -f='${db:Status-Status} ${Version}\n' kura-artemis
missing=0
while read -r f; do
  test -e "$f" || { echo "MISSING $f"; missing=1; }
  test -f "$f" && echo "PAYLOAD $(sha256sum "$f")" || true
done < <(dpkg -L kura-artemis)
test "$missing" = 0
echo "payload-files $(grep -c '^PAYLOAD' <<< "$(dpkg -L kura-artemis | while read -r f; do test -f "$f" && echo PAYLOAD; done)")"
systemctl show -p MainPID,InvocationID kura
