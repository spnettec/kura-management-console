#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
d=(docker --context orbstack)
test "$( "${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r196-no-dispatch-terminal none []'
test "$( "${d[@]}" exec "$id" stat -c '%d:%i' /)" = "$(jq -r .root "$e/before-upgrade-native.json")"
read -r sha deb < "$e/gwt-sha256.txt"
[[ "$sha" =~ ^[0-9a-f]{64}$ && "$deb" =~ ^kura-management-ui_.*_all\.deb$ ]]
test "$(shasum -a 256 "$r/artifacts/$deb" | awk '{print $1}')" = "$sha"
"${d[@]}" exec -i "$id" sh -ec 'umask 077; set -C; cat > "/srv/yofc-r196/packages/$1.deb"; printf "%s  /srv/yofc-r196/packages/%s.deb\n" "$1" "$1" | sha256sum -c' sh "$sha" < "$r/artifacts/$deb" > "$e/new-gwt-guest-sha.txt"
"${d[@]}" exec -i "$id" bash -s -- "$sha" > "$e/gwt-upgrade.log" 2>&1 <<'GUEST'
set -euo pipefail
cd /srv/yofc-r196
before=$(dpkg-query -W -f='${Version}' kura-management-ui)
candidate=$(dpkg-deb -f "packages/$1.deb" Version)
test "$(dpkg-deb -f "packages/$1.deb" Package)" = kura-management-ui
dpkg --compare-versions "$candidate" gt "$before"
printf 'old_version\t%s\nnew_version\t%s\n' "$before" "$candidate"
test "$(dpkg-query -W -f='${db:Status-Status}' kura-management-ui)" = installed
export APT_CONFIG="$PWD/offline-apt.conf"
apt-get install -q -y "$PWD/packages/$1.deb"
test "$(dpkg-query -W -f='${Version}' kura-management-ui)" = "$candidate"
test -z "$(dpkg --audit)"
test -L gwt.deb
ln -sf "packages/$1.deb" gwt.deb
GUEST
printf 'formal-gwt-debian-upgrade\t0\n' >> "$e/exit-codes.tsv"
bash "$(dirname "$r")/asset-clone-r187/control/wait-auth.sh" "$id" > "$e/candidate-auth.txt"
# Force a stable image of the normal Main after the maintenance hook.
"${d[@]}" exec -i "$id" python3 -B - < "$r/control/installed.py" > "$e/final-installed-payload.log"
awk -F '\t' '$1=="PAYLOAD"||$1=="TOTALS"' "$e/final-installed-payload.log" > "$e/final-installed-payload.tsv"
grep '^TOTALS' "$e/final-installed-payload.tsv"
printf 'paired-installed-candidate-payload\t0\n' >> "$e/exit-codes.tsv"
bash "$r/control/snapshot.sh" after-upgrade
