#!/bin/bash
set -euo pipefail
b="$PWD/.management-restart-20261201/nm-companion-removal-r144b"
docker --context orbstack run --rm --network none --memory 520m --cpus 1 --mount "type=bind,src=$b/verification,dst=/verify,readonly" --mount "type=bind,src=$b/private,dst=/private" -e KURA_NM_MAINTENANCE_TEST_OUTPUT=/private/plan --entrypoint /bin/bash sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977 -ec '
    /verify/nm-linux-test nm::coordinator::tests:: --test-threads=1
    /verify/nm-linux-test system_change::tests:: --test-threads=1
'
