#!/bin/bash
# Attach the remastered ISO, boot once; the unattended installer powers the VM off when done.
set -euo pipefail
S=/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/clock-broker-parallels-r346; R="$S/control/record.sh"
id=$(cat "$S/private/vm"); name='YOFC Clock Broker ARM64 R346 20261206'
$R parallels-attach prlctl set "$id" --device-set cdrom0 --image "$S/ubuntu-installer/r346-ubuntu-autoinstall.iso" --connect
$R parallels-boot-order prlctl set "$id" --device-bootorder "cdrom0 hdd0"
prlctl list -i "$id" | grep -F "Boot order"
$R parallels-install-start prlctl start "$id"
printf 'started %s\n' "$(date -u +%FT%TZ)" > "$S/evidence/install-started.txt"
