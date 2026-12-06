#!/bin/bash
# Remove the round's own container once it is parked and its evidence is archived.
set -euo pipefail
cd /Users/heyoulin/iot-kura-develop/git
r=.management-restart-20261201/component-install-interrupt-r355
id=$(cat "$r/evidence/id")
name=yofc-component-install-interrupt-r355-20261207
test "$(docker --context orbstack inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r355-component-install-interrupt []'
docker --context orbstack rm "$id"
if docker --context orbstack container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container $name after the round; evidence archived"
docker --context orbstack ps -a --format '{{.ID}} {{.Names}} {{.Status}}' | sort
