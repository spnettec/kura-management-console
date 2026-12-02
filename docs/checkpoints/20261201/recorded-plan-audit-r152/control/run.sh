#!/bin/bash
set -euo pipefail
b=$(cd "$(dirname "$0")/.." && pwd)
base=$(dirname "$b")
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1000m
label=$1
shift
code=0
mvn -B -o -s "$base/gwt-frozen-r51/control/maven-central-mirror.xml" "-Dmaven.repo.local=$b/cache" "-Dmaven.repo.local.tail=$base/nm-native-handback-r137/maven,$base/message-api-r50/maven" "-Dkura.build.qualifier=202612030252" "$@" > "$b/evidence/$label.log" 2>&1 || code=$?
echo "$code" > "$b/evidence/$label.exit"
tail -10 "$b/evidence/$label.log"
exit "$code"
