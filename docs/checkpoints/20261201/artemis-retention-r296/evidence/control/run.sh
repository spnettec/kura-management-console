#!/bin/bash
# Host-side driver for R296. One step per invocation so every step is recorded before the next.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; c="$r/control"
id=$(cat "$e/id"); g=(orbctl run -m "$id" -u root)
record() { "$c/record.sh" "$@"; }
push() { for f in "$@"; do "${g[@]}" sh -ec 'umask 077; cat > "/srv/yofc-r296/$1"' sh "$(basename "$f")" < "$f"; done; }
case "${1:?step}" in
create) bash "$c/create.sh" ;;
stage) python3 "$c/stage.py" | tee "$e/stage.log"; awk -F'\t' '{print $2"  packages/"$1".deb"}' "$c/input-pins.tsv" | grep -v deps-ssh > "$e/packages.sha256"; "${g[@]}" sh -ec 'umask 077; cat > /srv/yofc-r296/packages.sha256' < "$e/packages.sha256" ;;
install) push "$c/install.sh"; record install "${g[@]}" bash /srv/yofc-r296/install.sh; record installed-main "${g[@]}" bash -s < "$c/main.sh" ;;
seeded) "${g[@]}" bash -ec 'cd /srv/yofc-r296/material; test ! -e stable-baseline.facts.json; cp seed.facts.json stable-baseline.facts.json'
    record installed-payload "${g[@]}" bash -s < "$c/payload.sh"
    record snapshots-installed "${g[@]}" bash -ec 'cd /srv/yofc-r296; sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml > snapshots-after-seed.txt; cat snapshots-after-seed.txt'
    record installed-artemis-factory "${g[@]}" bash -ec 'grep -c "org.eclipse.kura.broker.artemis" /var/log/kura.log; ss -H -ltnp "( sport = :28983 )"' ;;
purge) push "$c/purge-artemis.sh" "$c/restart-wait.sh" "$c/main.sh"
    record purge-direct "${g[@]}" bash /srv/yofc-r296/purge-artemis.sh
    record purged-restart "${g[@]}" bash /srv/yofc-r296/restart-wait.sh
    record purged-main "${g[@]}" bash -s < "$c/main.sh"
    record broker-absent "${g[@]}" python3 -B /srv/yofc-r296/material/broker-rest.py missing
    record mqtt-absent "${g[@]}" bash /srv/yofc-r296/material/mqtt-lifecycle.sh missing ;;
cold) "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    record cold-absent-stop bash -ec 'echo "poweroff requested"'
    for attempt in $(seq 1 90); do orbctl run -m "$id" -u root true >/dev/null 2>&1 && break; sleep 2; done
    for attempt in $(seq 1 60); do "${g[@]}" sh -ec 'systemctl is-active --quiet kura.service' 2>/dev/null && break; sleep 2; done
    push "$c/cold-absent-check.sh" "$c/main.sh"
    record cold-absent-check "${g[@]}" bash /srv/yofc-r296/cold-absent-check.sh
    record cold-absent-main "${g[@]}" bash -s < "$c/main.sh"
    record mqtt-absent-cold "${g[@]}" bash /srv/yofc-r296/material/mqtt-lifecycle.sh missing ;;
reinstall) push "$c/payload.sh" "$c/restart-wait.sh" "$c/main.sh" "$c/final-material.sh"
    record reinstall-retained "${g[@]}" bash -ec 'cd /srv/yofc-r296; apt-get install -y -qq ./artemis.deb; test -z "$(dpkg --audit)"'
    record reinstalled-payload "${g[@]}" bash -s < "$c/payload.sh"
    record reinstalled-restart "${g[@]}" bash /srv/yofc-r296/restart-wait.sh
    record reinstalled-main "${g[@]}" bash -s < "$c/main.sh"
    record broker-restored "${g[@]}" python3 -B /srv/yofc-r296/material/broker-rest.py restored
    record mqtt-restored "${g[@]}" bash /srv/yofc-r296/material/mqtt-lifecycle.sh restored
    record final-material "${g[@]}" bash /srv/yofc-r296/final-material.sh
    record snapshots-reinstalled "${g[@]}" bash -ec 'cd /srv/yofc-r296; sha256sum /opt/eclipse/kura/user/snapshots/snapshot_*.xml > snapshots-after-reinstall.txt; cat snapshots-after-reinstall.txt'
    cmp <(awk '/^PAYLOAD/{print $2, $3}' "$e/installed-payload.log" | sort) <(awk '/^PAYLOAD/{print $2, $3}' "$e/reinstalled-payload.log" | sort) && echo "payload identical after reinstall" | tee "$e/payload-identical.txt" ;;
park) record park orbctl stop "$id"; orbctl list | grep -c running ;;
*) exit 2 ;;
esac
