#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/nm-native-stopped-r129"
test -z "$(prlctl list -o uuid --no-header | xargs)"
capture() {
    local label=$1 rc=0; shift
    "$@" >"$b/evidence/$label.log" 2>&1 || rc=$?
    printf '%s\n' "$rc" >"$b/evidence/$label.exit"
    tail -12 "$b/evidence/$label.log"
    return "$rc"
}
capture linux-test-build-driver bash "$b/control/build-linux-tests.sh"
rust=sha256:7cf1e580ef5539f03b58560753e8ab84c8c360960d99dff714004aa98f203977
(cd "$b/verification" && shasum -a256 -c nm-linux-test.sha256)
capture linux-nm-stopped-lineage docker --context orbstack run --rm --network none --memory 780m --cpus 2 \
    --label com.yofc.acceptance.run=r129-test --mount "type=bind,src=$b/verification,dst=/verification,readonly" \
    --entrypoint /bin/bash "$rust" -ec 'uname -m; /verification/nm-linux-test nm::handover::startup::tests nm::handover::initialization::tests nm::handover::native::lineage --test-threads=1'
