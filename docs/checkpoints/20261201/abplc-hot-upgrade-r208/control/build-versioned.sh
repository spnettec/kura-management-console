#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
workspace=$(cd "$r/../.." && pwd)
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/maven/bin:$PATH"
export MAVEN_OPTS='-Xmx1600m -XX:ActiveProcessorCount=3'
phase=$1
case "$phase" in
  control) modules=(-pl :yofc-iot-apps-abplc -am) ;;
  successor) modules=() ;;
  *) exit 2 ;;
esac
src="$r/private/source-versioned-$phase"
test -z "$(git -C "$src" status --porcelain)"
git -C "$src" rev-parse HEAD > "$r/evidence/resume/$phase-revision"
qualifier=$(date -u +%Y%m%d%H%M%S)
printf '%s\n' "$qualifier" > "$r/evidence/resume/$phase-qualifier"
tails="$workspace/.management-restart-20261201/nm-native-handback-r137/maven,$workspace/.management-restart-20261201/message-api-r50/maven,$workspace/.management-restart-20261201/candidate-r85/maven,$HOME/.m2/repository"
mirror="$workspace/.management-restart-20261201/gwt-frozen-r51/control/maven-central-mirror.xml"
rc=0
mvn -B -o -s "$mirror" "-Dmaven.repo.local=$r/cache" "-Dmaven.repo.local.tail=$tails" \
  -f "$src/pom.xml" ${modules[@]+"${modules[@]}"} "-Dkura.build.qualifier=$qualifier" \
  -Dmaven.test.skip=false -DskipTests=false clean install > "$r/evidence/resume/build-$phase.log" 2>&1 || rc=$?
printf 'build-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/resume/exit-codes.tsv"
exit "$rc"
