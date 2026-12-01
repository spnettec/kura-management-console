set -euo pipefail
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f1)" = "$2"
test "$(ls /sys/class/net)" = lo
cd /srv/yofc-r34
printf 'Root=%s\nMachineSHA=%s\n' "$1" "$2"
sha256sum --strict -c candidate-deb.sha256 baseline-ready.sha256
old=$(dpkg-query -W -f='${Version}' kura-deployment)
test "$old" = 2.0.0+api2~git20261201140856.a880ba4-1
test "$(dpkg-query -W -f='${db:Status-Status}' kura-deployment)" = installed
new=$(dpkg-deb -f kura-deployment-candidate.deb Version)
test "$new" = "$3"
dpkg --compare-versions "$old" lt "$new"
printf '%s < %s, exit=0\n' "$old" "$new"
dpkg-deb -f kura-deployment-candidate.deb Package Architecture Pre-Depends
test "$(dpkg-deb -f kura-deployment-candidate.deb Pre-Depends)" = 'kura-core-osgi-api2'
dpkg-query -W -f='${Provides}\n' kura-core | tr ',' '\n' | grep -Fx 'kura-core-osgi-api2'
test ! -e /opt/eclipse/kura/data/system-update-r34
: > candidate-installed-expected.sha256
while read -r hash path; do
    actual=$(dpkg-deb --fsys-tarfile kura-deployment-candidate.deb | tar -xOf - ".$path" | sha256sum | cut -d' ' -f1)
    printf '%s  %s\n' "$actual" "$path" >> candidate-installed-expected.sha256
done < predecessor-installed-expected.sha256
cut -d ' ' -f1 candidate-installed-expected.sha256 | head -2 | cmp - reactor-jars.txt
printf 'Packaged Deployment and FileMove provider JARs match both reactor JARs\n'
systemctl stop kura.service
test "$(systemctl show -p MainPID --value kura.service)" = 0
dpkg --unpack /srv/yofc-r34/kura-deployment-candidate.deb
test "$(dpkg-query -W -f='${db:Status-Status}' kura-deployment)" = unpacked
printf 'Deployment unpacked, Main=%s\n' "$(systemctl show -p MainPID --value kura.service)"
dpkg --configure kura-deployment
test "$(dpkg-query -W -f='${Version} ${db:Status-Status}' kura-deployment)" = "$new installed"
test -z "$(dpkg --audit)"
sha256sum --strict -c candidate-installed-expected.sha256 core-installed-expected.sha256 cloud-installed-expected.sha256 baseline-ready.sha256
code=$(curl -ksS -o /dev/null -w '%{http_code}' https://127.0.0.1:9443/)
test "$code" = 200
printf 'recovery HTTPS 9443 / %s\n' "$code"
