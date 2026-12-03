#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
base=$(dirname "$r")
workspace=$(dirname "$base")
e="$r/evidence"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1200m
date -u '+%Y%m%d%H%M%S' > "$e/qualifier"
qualifier=$(cat "$e/qualifier")
revision=$(cat "$e/core-revision")
java -version > "$e/java-version.log" 2>&1
mvn -v > "$e/maven-version.log" 2>&1
checkout="$r/core-source"
git -C "$workspace/kura" worktree add --detach "$checkout" "$revision" > "$e/core-checkout.log" 2>&1
test "$(git -C "$checkout" rev-parse HEAD)" = "$revision"
test -z "$(git -C "$checkout" status --porcelain)"
m=(mvn -B -o -s "$base/gwt-frozen-r51/control/maven-central-mirror.xml"
    "-Dmaven.repo.local=$r/cache" "-Dmaven.repo.local.tail=$base/gwt-concurrent-history-r182/cache,$base/nm-native-handback-r137/maven,$base/message-api-r50/maven"
    "-Dkura.build.qualifier=$qualifier")
run() {
    local label=$1 rc=0
    shift
    printf '%q ' "$@" > "$e/$label.command"
    printf '\n' >> "$e/$label.command"
    "$@" > "$e/$label.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$label" "$rc" >> "$e/exit-codes.tsv"
    tail -8 "$e/$label.log"
    return "$rc"
}
cd "$checkout"
run build-support "${m[@]}" -f build-support/pom.xml -Dmaven.test.skip=true clean install
run core-reactor "${m[@]}" -f kura/pom.xml -Dmaven.test.skip=true clean install
run core-deb "${m[@]}" -f kura/distrib/pom.xml -Parch-aarch64,!arch-x86_64 -Dmaven.test.skip=true clean install
deb=(kura/distrib/kura-core/target/*_arm64.deb)
test "${#deb[@]}" = 1 && test -s "${deb[0]}"
cp -p "${deb[0]}" "$r/artifacts/"
(cd "$r/artifacts" && shasum -a 256 -- "${deb[0]##*/}") > "$e/core-sha256.txt"
shasum -a 256 kura/distrib/src/main/resources/unfiltered/pkg/bin/kura_key_service.py | awk '{print $1}' > "$e/source-service.sha256"
