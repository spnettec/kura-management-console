#!/bin/bash
# Run a guest-side script in the R277b dual-WAN gateway (parked scene) as root.
id=$(cat /Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/nm-vm-boot-fresh-r277/evidence/id)
exec orbctl run -m "$id" -u root -w / bash -c "$(cat "$1")"
