#!/bin/bash
set -euo pipefail
cd /srv/yofc-r155
test "$(hostname)" = yofc-six-component-release-r155-20261203
phase=$1
role=$2
core=$(realpath /opt/eclipse/kura)
p=("$core"/plugins/4s/org.eclipse.kura.script.provider-*.jar)
test "${#p[@]}" = 1
test -f "${p[0]}"
dpkg-query -S "${p[0]}"
sha256sum "${p[0]}"
test ! -e /opt/eclipse/kura/siblings/wires/4s/org.eclipse.kura.script.provider-1.0.0-SNAPSHOT.jar
if [[ "$role" = wires ]]; then
    dpkg-query -L kura-wires | grep 'org.eclipse.kura.wire.script.tools.*jar$'
    test "$(dpkg-query -L kura-wires | grep -c 'org.eclipse.kura.script.provider' || :)" = 0
else
    test ! -e /opt/eclipse/kura/siblings/wires/4s/org.eclipse.kura.wire.script.tools-3.0.0-SNAPSHOT.jar
fi
java -Xmx384m -cp "classes:$core/plugins/org.eclipse.osgi-3.24.100.jar" Check "framework-$phase" "$role"
