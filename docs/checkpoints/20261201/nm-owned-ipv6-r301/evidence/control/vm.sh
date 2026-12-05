#!/bin/bash
# Run a guest-side script inside the parked R297 owned gateway (same VM, same Root) as root.
id=$(cat /Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/nm-owned-services-r297/vm/evidence/id)
exec orbctl run -m "$id" -u root -w / bash -c "$(cat "$1")"
