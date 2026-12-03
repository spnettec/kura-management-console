#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
d=(docker --context orbstack)
test "$("${d[@]}" inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'r210-wires-direct-purge []'
g=("${d[@]}" exec -i "$id")
phase=$1
case "$phase" in
setup|replace-live)
    build="$r/private/observer-build"
    mkdir -p "$build/classes"
    "${g[@]}" cat /opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar > "$build/kura-api.jar"
    "${g[@]}" cat /opt/eclipse/kura/plugins/org.eclipse.osgi-3.24.100.jar > "$build/osgi.jar"
    "${g[@]}" cat /opt/eclipse/kura/plugins/2/org.osgi.service.wireadmin-1.0.2.jar > "$build/wireadmin.jar"
    java_home=$(/usr/libexec/java_home -v 21)
    "$java_home/bin/javac" --release 21 -cp "$build/kura-api.jar:$build/osgi.jar:$build/wireadmin.jar" \
        -d "$build/classes" "$r/control/ScriptObserver.java"
    "$java_home/bin/jar" --create --file "$r/private/testing.yofc.r210.observer.jar" \
        --manifest "$r/control/observer.mf" -C "$build/classes" .
    shasum -a 256 "$r/private/testing.yofc.r210.observer.jar"
    if [[ "$phase" == replace-live ]]; then
        "${d[@]}" cp "$r/private/testing.yofc.r210.observer.jar" "$id:/srv/yofc-r210/observer-corrected.jar"
        "${g[@]}" bash -s -- "$2" <<'GUEST'
set -euo pipefail
bundle=$1
[[ "$bundle" =~ ^[0-9]+$ ]]
work=/srv/yofc-r210
app=/opt/eclipse/kura
probe=$app/data/r210-observer
extension=$app/siblings/testing-r210
sha256sum --status -c "$work/machine.sha256"
test "$(stat -c %d:%i /)" = "$(cat "$work/root")"
p=$(systemctl show -p MainPID --value kura)
test "$p" -gt 1
test -f "$probe/seed.dispatch"
test -f "$probe/failure"
test -f "$probe/snapshot-id"
test ! -e "$probe/snapshot-id-qualified"
grep -Fq 'ScriptObserver.verifyRuntime' "$probe/failure"
mv "$probe/run" "$probe/run-before-qualified"
mv "$probe/failure" "$probe/second-observation-failure"
install -m 0644 -o root -g root "$work/observer-corrected.jar" "$extension/observer-corrected.jar"
{ sleep 1; printf 'ss test.r210\n'; sleep .5
  printf 'update %s file:%s/observer-corrected.jar\n' "$bundle" "$extension"
  sleep 2; printf 'ss test.r210\n'; sleep 1
} | telnet 127.0.0.1 5002 | tee "$work/observer-update.console"
grep -Fq 'test.r210.script-observer_1.0.2' "$work/observer-update.console"
install -m 0644 -o root -g root "$work/observer-corrected.jar" "$extension/6s/testing.yofc.r210.observer.jar"
test "$(systemctl show -p MainPID --value kura)" = "$p"
GUEST
        exit
    fi
    "${d[@]}" cp "$r/private/testing.yofc.r210.observer.jar" "$id:/srv/yofc-r210/observer.jar"
    "${g[@]}" bash -se <<'GUEST'
set -euo pipefail
work=/srv/yofc-r210
app=/opt/eclipse/kura
test "$(hostname)" = yofc-wires-direct-purge-r210-20261203
test ! -e "$app/siblings/testing-r210"
test ! -e "$work/root"
stat -c '%d:%i' / > "$work/root"
sha256sum /etc/machine-id > "$work/machine.sha256"
busctl --json=short call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId > "$work/dbus.original"
systemctl stop kura
test "$(systemctl show -p MainPID --value kura)" = 0
install -d -m 0755 -o root -g root "$app/siblings/testing-r210/6s"
install -m 0644 -o root -g root "$work/observer.jar" "$app/siblings/testing-r210/6s/testing.yofc.r210.observer.jar"
install -d -m 0700 -o kurad -g kurad "$app/data/r210-observer"
source "$app/libexec/addons/wires/sibling_registry.sh"
update_sibling_registry install testing-r210 /opt/eclipse kura
systemctl start kura
GUEST
    ;;
qualified|absent|restored)
    pid=$("${g[@]}" systemctl show -p MainPID --value kura)
    test "$pid" -gt 1
    "${d[@]}" exec -i -u kurad "$id" bash -s -- "$phase" "$pid" <<'GUEST'
set -euo pipefail
umask 077
cd /opt/eclipse/kura/data/r210-observer
test ! -e "$1.dispatch"
test ! -e failure
if test -e run; then mv run "run-before-$1"; fi
set -C
printf '%s %s\n' "$1" "$2" > run
for attempt in {1..110}; do
    if test -f "$1.passed"; then cat "$1.receipt"; exit 0; fi
    if test -f failure; then cat "$1.receipt" failure; exit 7; fi
    sleep .5
done
exit 8
GUEST
    ;;
*) exit 2;;
esac
