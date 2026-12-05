#!/bin/bash
# R40 lesson: /etc/kura is 0700 root:root, so the kurad Main cannot traverse to fixture PKCS12 stores below it.
# Copy the same test stores to a Main-group-readable, non-writable path; the broker configuration path is then repaired through REST.
set -euo pipefail
umask 077
cd /srv/yofc-r296/material
mapfile -t identity < identity.txt
test "$(stat -c '%d:%i' /)" = "${identity[0]}"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "${identity[1]}"
test "$(hostname)" = yofc-artemis-retention-r296-20261205
stat -c '%n %U:%G %a' /etc/kura /etc/kura/r296-artemis
test "$(stat -c '%U:%G %a' /etc/kura)" = 'root:root 700'
install -d -m 0750 -o root -g kurad /usr/local/share/yofc-r296-artemis
install -m 0640 -o root -g kurad /etc/kura/r296-artemis/broker-key.p12 /etc/kura/r296-artemis/broker-trust.p12 /usr/local/share/yofc-r296-artemis/
cmp /etc/kura/r296-artemis/broker-key.p12 /usr/local/share/yofc-r296-artemis/broker-key.p12
cmp /etc/kura/r296-artemis/broker-trust.p12 /usr/local/share/yofc-r296-artemis/broker-trust.p12
p=$(systemctl show -p MainPID --value kura.service); test "$p" -gt 1
# The Main UID can read but not write the repaired stores; the original path stays unreadable to it.
setpriv --reuid=kurad --regid=kurad --init-groups --bounding-set=-all --inh-caps=-all --ambient-caps=-all --no-new-privs bash -ec '
  test -r /usr/local/share/yofc-r296-artemis/broker-key.p12 && test -r /usr/local/share/yofc-r296-artemis/broker-trust.p12
  test ! -w /usr/local/share/yofc-r296-artemis/broker-key.p12
  test ! -r /etc/kura/r296-artemis/broker-key.p12
  echo "Main uid $(id -u): repaired stores readable, not writable; original path unreadable"'
stat -c '%n %U:%G %a' /usr/local/share/yofc-r296-artemis /usr/local/share/yofc-r296-artemis/*
echo repaired
