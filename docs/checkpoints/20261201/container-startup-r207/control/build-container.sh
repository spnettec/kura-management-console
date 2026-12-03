#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
workspace=$(cd "$r/../.." && pwd)
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/maven/bin:$PATH"
export MAVEN_OPTS='-Xmx1000m -XX:ActiveProcessorCount=3'
phase=$1
case "$phase" in support|test|package) ;; *) exit 2;; esac
cache="$r/cache"
tail_repos="$workspace/.management-restart-20261201/nm-native-handback-r137/maven,$workspace/.management-restart-20261201/message-api-r50/maven,$workspace/.management-restart-20261201/candidate-r85/maven"
mirror="$workspace/.management-restart-20261201/gwt-frozen-r51/control/maven-central-mirror.xml"
m=(mvn -B -o -s "$mirror" "-Dmaven.repo.local=$cache" "-Dmaven.repo.local.tail=$tail_repos")
rc=0
if [[ "$phase" == support ]]; then
    python3.12 "$r/control/seed-api-cache.py"
    "${m[@]}" -f "$workspace/kura/build-support/kura-build-bom/pom.xml" -N install > "$r/evidence/build-bom.log" 2>&1
    "${m[@]}" -f "$workspace/kura/build-support/kura-build-parent/pom.xml" -N install > "$r/evidence/build-parent.log" 2>&1
elif [[ "$phase" == test ]]; then
    "${m[@]}" -f "$workspace/kura-container/pom.xml" -pl bundles/org.eclipse.kura.container.orchestration.provider -am \
        -Dtest=ContainerApiNegotiationTest -Dsurefire.failIfNoSpecifiedTests=false test > "$r/evidence/negotiation-tests.log" 2>&1 || rc=$?
else
    test -z "$(git -C "$workspace/kura-container" status --porcelain)"
    git -C "$workspace/kura-container" rev-parse HEAD > "$r/evidence/container-revision"
    qualifier=$(date -u '+%Y%m%d%H%M%S')
    printf '%s\n' "$qualifier" > "$r/evidence/container-qualifier"
    java -version > "$r/evidence/java-version.log" 2>&1
    mvn -v > "$r/evidence/maven-version.log" 2>&1
    "${m[@]}" -f "$workspace/kura-container/pom.xml" "-Dkura.build.qualifier=$qualifier" \
        -Dmaven.test.skip=false -DskipTests=false install > "$r/evidence/formal-container-build.log" 2>&1 || rc=$?
fi
printf 'build-container-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
exit "$rc"
