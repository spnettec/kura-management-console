#!/bin/bash
# Maven for R379: offline, JDK 21, a fresh local repository for this round, and the retained caches as read-only tails.
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd); b=$(dirname "$r")
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1500m
exec mvn -B -o -s "$b/gwt-frozen-r51/control/maven-central-mirror.xml" "-Dmaven.repo.local=$r/maven" \
    "-Dmaven.repo.local.tail=$b/network-recovery-r218/cache,$b/multi-provider-key-r213/cache,$b/nm-native-handback-r137/maven,$b/message-api-r50/maven,$HOME/.m2/repository" "$@"
