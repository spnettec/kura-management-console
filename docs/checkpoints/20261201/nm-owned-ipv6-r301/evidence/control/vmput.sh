#!/bin/bash
# Copy a host file into the R297 owned gateway (root) at an absolute guest path.
id=$(cat /Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/nm-owned-services-r297/vm/evidence/id)
src=$1; dst=$2
orbctl run -m "$id" -u root -w / bash -c "cat > '$dst' <<'R301EOF'
$(cat "$src")
R301EOF
chmod 0600 '$dst'; sha256sum '$dst'"
