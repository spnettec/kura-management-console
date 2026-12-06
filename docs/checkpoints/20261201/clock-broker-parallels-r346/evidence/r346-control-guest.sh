#!/bin/bash
# Run one guest script with root through the pinned SSH identity; one log and one exit-code row per step.
set -euo pipefail
S=/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/clock-broker-parallels-r346
ip=$(cat "$S/private/ip")
ssh=(ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$S/private/known_hosts" -o GlobalKnownHostsFile=/dev/null -o IdentitiesOnly=yes -o ConnectTimeout=10 -i "$S/private/r346-ssh" "r346ops@$ip")
label=$1; shift
exec "$S/control/record.sh" "$label" "${ssh[@]}" sudo -n /bin/bash -s -- "$@"
