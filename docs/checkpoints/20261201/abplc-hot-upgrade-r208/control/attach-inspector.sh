#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
phase=$1
d=$(cat "$r/evidence/id")
docker --context orbstack exec "$d" bash -ec '
  test "$(stat -c %d:%i /)" = 1048610:12980865
  test "$(sha256sum /etc/machine-id | cut -d " " -f1)" = 40afdedc10ed024609f6da4324fa8453a35f10851c2955c2785cc037cd42dbfa
  p=$(systemctl show --value -p MainPID kura)
  a=/usr/local/lib/yofc-r208-peer/inspector.jar
  timeout 15s setpriv --reuid=kurad --regid=kurad --init-groups \
    --bounding-set=-all,+net_bind_service --inh-caps=-all,+net_bind_service \
    --ambient-caps=+net_bind_service --no-new-privs java --add-modules jdk.attach \
    -cp "$a" AttachInspector "$p" "$a" "$1"
  cat "/opt/eclipse/kura/data/r208-observer/attach-$1.txt"
' sh "$phase" > "$r/evidence/resume/live-$phase.txt" 2> "$r/evidence/resume/attach-$phase.stderr"
