#!/bin/bash
# Builds the Core deb from the committed fix in a detached worktree, with the same three Maven steps and the same
# cache chain the release Core was built with (R291): build-support, the kura reactor, the distrib deb.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); base=$(dirname "$r"); workspace=$(dirname "$base"); e="$r/evidence"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1500m PYTHONDONTWRITEBYTECODE=1
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$e/qualifier"
revision=$(git -C "$workspace/kura" rev-parse HEAD); printf '%s\n' "$revision" > "$e/core-revision"
java -version > "$e/java-version.log" 2>&1; mvn -v > "$e/maven-version.log" 2>&1
checkout="$r/core-source"
test ! -e "$checkout"
git -C "$workspace/kura" worktree add --detach "$checkout" "$revision" > "$e/core-checkout.log" 2>&1
test "$(git -C "$checkout" rev-parse HEAD)" = "$revision"
test -z "$(git -C "$checkout" status --porcelain)"
run() { local label=$1; shift; "$r/control/record.sh" "$label" "$@"; }
cd "$checkout"
run build-support bash "$r/control/maven.sh" -f build-support/pom.xml "-Dkura.build.qualifier=$qualifier" -Dmaven.test.skip=true clean install
run core-reactor bash "$r/control/maven.sh" -f kura/pom.xml "-Dkura.build.qualifier=$qualifier" -Dmaven.test.skip=true clean install
run core-deb bash "$r/control/maven.sh" -f kura/distrib/pom.xml -Parch-aarch64,\!arch-x86_64 "-Dkura.build.qualifier=$qualifier" -Dmaven.test.skip=true clean install
deb=(kura/distrib/kura-core/target/*_arm64.deb)
test "${#deb[@]}" = 1 && test -s "${deb[0]}"
mkdir "$r/artifacts"; cp -p "${deb[0]}" "$r/artifacts/"
(cd "$r/artifacts" && shasum -a 256 -- "${deb[0]##*/}") > "$e/core-sha256.txt"
echo "=== core deb built from $revision: $(cat "$e/core-sha256.txt")"
