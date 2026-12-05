#!/bin/bash
# Fresh isolated OrbStack VM with the runtime dependencies (apt has network through OrbStack), no Kura installed.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); e="$r/evidence"
vm=yofc-artemis-retention-r296-20261205
record() { "$r/control/record.sh" "$@"; }
! orbctl list --format json | python3 -c 'import json,sys; assert all(v["name"]!=sys.argv[1] for v in json.load(sys.stdin))' "$vm"
orbctl list -f json | jq -r '.[]|select(.state=="running")|[.id,.name]|@tsv' > "$e/before-orb-running.tsv"
record create orbctl create --arch arm64 --memory 3G --cpus 2 --isolated debian:trixie "$vm"
orbctl info "$vm" | head -8 > "$e/gateway-id.txt"; id=$(awk '/^ID:/{print $2}' "$e/gateway-id.txt"); printf '%s\n' "$id" > "$e/id"
record deps orbctl run -m "$id" -u root -w / sh -ec 'apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 install -y -qq --no-install-recommends openjdk-21-jre-headless network-manager python3 openssl nftables iptables netcat-openbsd dbus isc-dhcp-client bind9-utils dnsmasq-base gpsd libssl3 mosquitto-clients; systemctl is-active NetworkManager; test ! -e /opt/eclipse/kura; mkdir -m 700 -p /srv/yofc-r296/packages; cat /proc/sys/kernel/random/boot_id > /srv/yofc-r296/boot-before; stat -c "%d:%i" / > /srv/yofc-r296/root; sha256sum /etc/machine-id > /srv/yofc-r296/machine.sha256; test -z "$(dpkg --audit)"; echo staged-dir'
