#!/bin/bash
# Remaster the server ISO with the autoinstall data and grub entry, as R37 did (xorriso in a Debian container).
set -euo pipefail
S="/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/clock-broker-parallels-r346"; R="$S/control/record.sh"
$R parallels-remaster docker run --rm -v "$S/ubuntu-installer:/work" -v "$S/../parallels-fixture/media:/input:ro" debian:trixie bash -c '
set -e; export DEBIAN_FRONTEND=noninteractive
apt-get update -q >/dev/null; apt-get install -y -q xorriso >/dev/null
xorriso -indev /input/ubuntu-26.04.1-live-server-arm64.iso -outdev /work/r346-ubuntu-autoinstall.iso \
  -volid "Ubuntu-Server 26.04.1 LTS arm64" -joliet on -rockridge on -boot_image any replay \
  -map /work/autoinstall.yaml /autoinstall.yaml -map /work/grub.cfg /boot/grub/grub.cfg'
$R parallels-remaster-sha shasum -a 256 "$S/ubuntu-installer/r346-ubuntu-autoinstall.iso"
tail -3 "$S/evidence/parallels-remaster.log"
