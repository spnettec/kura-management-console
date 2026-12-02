#!/bin/bash
set -euo pipefail
b=$(cd "$(dirname "$0")/.." && pwd)
s="$b/release/kura"
test "$(git -C "$s" rev-parse HEAD)" = "$(cat "$b/evidence/core-revision")"
test -z "$(git -C "$s" status --porcelain)"
if [[ ${1:-all} = all ]]; then
 bash "$b/control/run.sh" release-support -f "$s/build-support/pom.xml" -Dmaven.test.skip=true clean install
fi
bash "$b/control/run.sh" release-core -f "$s/kura/pom.xml" -Dmaven.test.skip=true clean install
bash "$b/control/run.sh" release-deb -f "$s/kura/distrib/pom.xml" '-Parch-aarch64,!arch-x86_64' -Dmaven.test.skip=true clean install
cp "$s"/kura/distrib/kura-core/target/*_arm64.deb "$b/artifacts/"
bash "$b/control/run.sh" release-fixtures -f "$s/build-support/kura-configuration-test-fixtures/pom.xml" clean install
R152_SOURCE="$s" bash "$b/control/events.sh" release-runtime
