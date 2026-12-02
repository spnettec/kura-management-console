#!/bin/bash
set -euo pipefail
b="$PWD/.management-restart-20261201/nm-native-retirement-r130"
(cd "$b/verification" && shasum -a 256 -c nm-linux-test.sha256)
docker --context orbstack run --rm --network none --memory 780m --cpus 2 --label com.yofc.acceptance.run=r130-test --mount "type=bind,src=$b/verification,dst=/verification,readonly" --entrypoint /bin/bash sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977 -ec 'uname -m; /verification/nm-linux-test nm:: system_change::tests --test-threads=1'
