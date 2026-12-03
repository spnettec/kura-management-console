#!/bin/bash
set -euo pipefail
scene=$(cd "$(dirname "$0")/.." && pwd)
ws=$(cd "$scene/../.." && pwd)
cache=$scene/private/maven
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/maven/bin:$PATH"
export MAVEN_OPTS='-Xmx1400m -XX:ActiveProcessorCount=3'
tails="$ws/.management-restart-20261201/nm-native-handback-r137/maven,$ws/.management-restart-20261201/message-api-r50/maven,$ws/.management-restart-20261201/candidate-r85/maven,$HOME/.m2/repository"
mirror="$ws/.management-restart-20261201/gwt-frozen-r51/control/maven-central-mirror.xml"
phase=$1
src=$ws/kura-deployment
cd "$src"
git rev-parse HEAD
java -version
mvn -version
case "$phase" in
tests)
    goals=(clean verify)
    ;;
package)
    test -z "$(git status --porcelain --untracked-files=normal)"
    goals=(clean install)
    ;;
*) exit 2;;
esac
mvn -B -o -s "$mirror" "-Dmaven.repo.local=$cache" "-Dmaven.repo.local.tail=$tails" \
    "-Dkura.build.qualifier=$(date -u +%Y%m%d%H%M%S)" -Dmaven.test.skip=false -DskipTests=false "${goals[@]}"
