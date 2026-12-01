#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"; b="$r/.."
name=yofc-agent-cold-r69-20261202
stage=/var/tmp/r69
old=("$b"/config-deb-r65/artifacts/kura_*.deb)
new=("$b"/reader-upgrade-r67/artifacts/kura_*.deb)
hash(){ shasum -a 256 "$1" | cut -d' ' -f1; }
test "$(hash "${old[0]}")" = 9fe7b7ed2042bc7cf1063d7f8dfc5aafecd671527b957eef52f99a22064ee888
test ! -e "$e/native-id"
orbctl list -r -f json | jq -e 'all(.[];.id=="01M8RG4NQQ4MX3X2VCGE9BRFWF")' >/dev/null
orbctl list -f json | jq -e --arg n "$name" 'all(.[];.name!=$n)' >/dev/null
orbctl create --arch arm64 --cpus 2 --memory 2200 --isolated --isolate-network debian:13 "$name" > "$e/create.log" 2>&1
id=$(orbctl list -f json | jq -er --arg n "$name" '.[]|select(.name==$n and .config.isolated and .config.isolate_network)|.id')
echo "$id" > "$e/native-id"
guest(){ orbctl run -m "$id" -u root "$@"; }
record(){ local label=$1 rc=0; shift; "$@" > "$e/$label.log" 2>&1 || rc=$?; printf '%s\t%s\n' "$label" "$rc" >> "$e/exit-codes.tsv"; return "$rc"; }
guest sh -ec '. /etc/os-release; test "$ID:$VERSION_ID" = debian:13; test "$(dpkg --print-architecture)" = arm64; test "$(hostname)" = "$1"; test ! -e /var/tmp/r69; test ! -e /opt/eclipse/kura; install -d -m0755 /var/tmp/r69; stat -c %d:%i /; cat /proc/sys/kernel/random/boot_id; sha256sum /etc/machine-id | cut -c1-64' sh "$name" > "$e/identity.txt"
root=$(sed -n '1p' "$e/identity.txt"); boot=$(sed -n '2p' "$e/identity.txt"); machine=$(sed -n '3p' "$e/identity.txt")
send(){ guest sh -ec 'test ! -e "$1"; cat > "$1"; echo "$2  $1" | sha256sum -c -' sh "$stage/$2" "$(hash "$1")" < "$1"; }
send "${old[0]}" predecessor.deb; send "${new[0]}" candidate.deb; send "$r/artifacts/probe.jar" probe.jar; send "$r/control/cold.sh" cold.sh
while IFS=$'	' read -r role pkg version arch commit digest path; do
    case "$role" in role|predecessor|successor) continue;; esac
    test "$(hash "$path")" = "$digest"
    send "$path" "$role.deb"
done < "$e/cohort.tsv"
record agent-install guest sh -ec 'export DEBIAN_FRONTEND=noninteractive; apt-get -q update; apt-get -qy --no-install-recommends install /var/tmp/r69/agent.deb'
record initial-install guest sh -ec 'export DEBIAN_FRONTEND=noninteractive; cd /var/tmp/r69; apt-get -qy --no-install-recommends install ./predecessor.deb; apt-get -qy --no-install-recommends install ./kura-networking.deb ./kura-management-ui.deb ./kura-deployment.deb ./kura-wires.deb; test -z "$(dpkg --audit)"'
observe(){ guest sh -ec '
 phase=$1; d=/opt/eclipse/kura/data/r69-settled
 systemctl stop kura
 if test "$phase" = seed; then test ! -e "$d"; install -d -m0700 -o kurad -g kurad "$d"; else test -e "$d/seed.passed"; fi
 test ! -e "$d/$phase.dispatch"
 install -m0644 /var/tmp/r69/probe.jar /opt/eclipse/kura/plugins/6s/r69-probe.jar
 printf "%s\n" "$phase" > "$d/run"
 systemctl start kura
 for i in $(seq 1 120); do
   if test -e "$d/$phase.passed"; then cat "$d/$phase.receipt"; break; fi
   if test -e "$d/failure"; then cat "$d/failure"; exit 7; fi
   sleep 1
 done
 test -e "$d/$phase.passed"; p=$(systemctl show -p MainPID --value kura)
 test "$(stat -c %u /proc/$p)" = "$(id -u kurad)"
 grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/$p/status
 grep -Eq "^CapEff:[[:space:]]+0000000000000400$" /proc/$p/status
 readlink /proc/$p/fd/9 | grep -i lease; readlink /proc/$p/exe; systemctl is-active kura NetworkManager
 ' sh "$1"; }
send "$r/control/agent.sh" agent.sh
record agent-initialize guest sh "$stage/agent.sh" init
record agent-before guest sh "$stage/agent.sh" capture
record baseline-provider observe seed
record unpack guest sh "$stage/cold.sh" "$root" "$machine" unpack "$boot" "$(hash "${new[0]}")"
record stop-after-unpack orbctl stop "$id"
orbctl info "$id" | grep -Fx 'State: stopped' > "$e/cold-stopped.txt"
record restart orbctl start "$id"
record configure guest sh "$stage/cold.sh" "$root" "$machine" configure "$boot" "$(cat "$e/candidate-manifest.sha256")" c30da562faa42901b81053848e092d70cfdea590f39abbecfb6ce93154f76e23
record successor-provider observe restore

record agent-after guest sh "$stage/agent.sh" check
record installed bash "$r/control/installed.sh"
