#!/bin/bash
# Stage 1: create the scene, then the two rounds (install interruption, unpacked/configure/downgrade).
set -euo pipefail
cd /Users/heyoulin/iot-kura-develop/git
r=.management-restart-20261201/component-artemis-r356e
bash "$r/control/prepare.sh"
START=0 END=99 bash "$r/control/cycle.sh" kura-artemis artemis artemis
echo "=== stage 1 done $(date +%H:%M:%S)"
