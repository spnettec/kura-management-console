#!/bin/bash
set -euo pipefail
umask 077
cd /srv/r142
test "$(hostname)" = yofc-nm-broker-r142-20261203
test "$(stat -c %d:%i /)" = 191:11723402
sha256sum --strict -c <<'SUM'
1c3a6f466ef3575319d4346b5c3eac479a736aa9eddf1291b8dba12775150431  agent.deb
ab9372c3081df3e2c92dc157a80fef62a003c7631aeffc6c3660091f535e2787  observer.deb
6cced5fccfbd80a25dfbd4bd17cc16372d08cb76c9d1159532ba0f668aa77c37  nftables_1.1.3-1_arm64.deb
d2e6ea88758058915bf65305897f29de4fcf6c2c4788f0797448963daee06ecc  /etc/machine-id
SUM
export DEBIAN_FRONTEND=noninteractive
dpkg -i ./nftables_1.1.3-1_arm64.deb ./agent.deb
id=$(cat /proc/sys/kernel/random/uuid)
printf '%s\n' "$id" > initialization.id
/usr/sbin/kura-agent-setup initialize --request-id "$id"
systemctl enable --now kura-management-agent-v2.service
timeout 20 bash -c 'until test -S /run/kura-management-agent-runtime/control.sock; do sleep 0.25; done'
systemctl is-active kura-management-agent-v2
dpkg -i ./observer.deb
dpkg --audit
dpkg-query -W -f '${Package} ${Version} ${db:Status-Abbrev}\n' kura-management-agent kura-management-nm-observer
