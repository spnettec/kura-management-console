#!/bin/sh
set -eu
cd /var/tmp/r73
test "$(hostname)" = yofc-legacy-csr-ui-r73-20261202
test ! -e /var/lib/kura-management-agent/certificate-requests
systemctl stop kura-management-agent
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
d=/var/lib/kura-management-agent/certificate-requests
install -d -m0700 "$d"
install -m0600 input.csr "$d/request.csr"
install -m0600 input-record.json "$d/pending.json"
sha256sum "$d/request.csr" "$d/pending.json" /etc/kura-management-agent/agent.env /var/lib/kura-management-agent/remote-management.json > continuity.sha256
dpkg -i ./new.deb
test "$(systemctl show -p MainPID --value kura-management-agent)" = 0
sha256sum --quiet --strict -c continuity.sha256
test ! -e "$d/agent.key"
dpkg --verify kura-management-console-installer
python3 -B /usr/lib/kura-management-console/installer.py agent-legacy-csr > public.json
python3 -c 'import json,pathlib;v=json.load(open("public.json"));assert set(v)=={"csrPem","gatewayId","csrSha256"} and v["csrPem"].encode()==pathlib.Path("input.csr").read_bytes()'
