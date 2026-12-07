#!/bin/bash
# R367 guest: the release Core is upgraded in place to the package built from the fix commit.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
umask 077
cd /srv/yofc-r367
expected=$1
test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = 'installed 6.0.0+api2~git20261205025458.a04b2f5-1'
dpkg --compare-versions "$(dpkg-deb -f core-fixed.deb Version)" gt "$(dpkg-query -W -f='${Version}' kura-core)" && echo "the fixed package is newer than the installed release package: $(dpkg-query -W -f='${Version}' kura-core) -> $(dpkg-deb -f core-fixed.deb Version)"
sha256sum core-fixed.deb | cut -c1-64 > upgrade.deb-sha256
systemctl stop kura; test "$(systemctl show -p MainPID --value kura)" = 0
rc=0; dpkg -i core-fixed.deb > upgrade.dpkg 2>&1 || rc=$?
grep -E "^(Preparing|Unpacking|Setting up)|Finished|reencrypt|rror" upgrade.dpkg | cut -c1-200 | tail -8
printf 'dpkg-install-core-fixed=%s\n' "$rc"; test "$rc" = 0
test "$(dpkg-query -W -f='${db:Status-Status} ${Version}' kura-core)" = "installed $(dpkg-deb -f core-fixed.deb Version)"
test -z "$(dpkg --audit)"; test ! -e /var/lib/kura-key-service/maintenance.json && echo "fence: absent"; test ! -e /opt/eclipse/.kura-preserve && echo "no upgrade recovery copy left"
jar=$(ls /opt/eclipse/kura/plugins/*/org.eclipse.kura.core.configuration-*.jar); echo "installed configuration bundle: $jar ($(sha256sum "$jar" | cut -c1-16)…)"
actual=$(unzip -p "$jar" org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker.class | sha256sum | cut -c1-64)
echo "tracker class in the installed bundle: $actual (built from the fix: $expected)"
test "$actual" = "$expected" && echo "the installed bundle carries the fixed tracker class"
echo "--- the installer's account of the upgrade:"
grep -h "Upgrade complete\|UPGRADE\|READY upgrade\|Finished" $(ls -t /var/log/kura_core_install_*.log | head -1) | cut -c1-160 | tail -6
systemctl start kura; sleep 3
