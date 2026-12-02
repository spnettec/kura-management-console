#!/bin/bash
set -euo pipefail
cd /srv/yofc-r151
test "$(hostname)" = yofc-wires-script-r151-20261203
test "$(dpkg --print-architecture)" = arm64
test -z "$(dpkg --audit)"
export DEBIAN_FRONTEND=noninteractive
core=$(dpkg-deb -f new-core.deb Version)
wires=$(dpkg-deb -f new-wires.deb Version)
old=$(dpkg-query -W -f='${Version}' kura-wires)
dpkg --compare-versions "$wires" gt "$old"
dpkg --compare-versions "$core" gt "$(dpkg-query -W -f='${Version}' kura-core)"
dpkg-deb -f new-wires.deb Package Version Pre-Depends
dpkg-deb -f new-core.deb Package Version Provides
rc=0
dpkg --unpack new-wires.deb >negative.log 2>&1 || rc=$?
cat negative.log
test "$rc" = 1
grep -q 'kura-core-wire-script-engine-v1' negative.log
test "$(dpkg-query -W -f='${Version}' kura-wires)" = "$old"
dpkg -i new-core.deb
dpkg -i new-wires.deb
test -z "$(dpkg --audit)"
test "$(dpkg-query -W -f='${Version}' kura-wires)" = "$wires"
