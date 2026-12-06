#!/bin/bash
# Continues R360: recover the sibling reinstall in the order the installer uses, then the remaining checks.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-purge-r360"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
"${d[@]}" cp "$r/control/recover.sh" "$id:/srv/yofc-r360/recover.sh"
C=("${d[@]}" exec "$id" bash /srv/yofc-r360/core.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r360/main.sh)
record recover-siblings-install "${d[@]}" exec "$id" bash /srv/yofc-r360/recover.sh
sleep 5
record main-after-siblings "${M[@]}"
record identity-after "${C[@]}" identity
record agent-after "${C[@]}" agent-after
record final-state "${g[@]}" bash -ec 'dpkg-query -W -f="\${Package} \${db:Status-Status} \${Version}\n" kura-core kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires; test -z "$(dpkg --audit)"; echo audit-end; printf "Registry="; paste -sd, /opt/eclipse/kura/framework/sibling-install-order; echo; cat /srv/yofc-r360/root; stat -c "Root %d:%i" /; sha256sum /etc/machine-id /etc/kura/credentials/kura_encryption_key /opt/eclipse/kura/user/snapshots/snapshot_*.xml'
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
for n in docker orb parallels; do echo "diff-$n lines=$(wc -l < "$r/evidence/diff-$n.txt" | tr -d ' ')"; done
echo "=== r360 paused after the final state; the container is kept parked until the record is written"
