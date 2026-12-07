#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
b=$(dirname "$r")
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1100m
exec mvn -B -o -s "$r/control/maven-central-mirror.xml" "-Dmaven.repo.local=$r/maven" \
    "-Dmaven.repo.local.tail=$b/firewall-provider-switch-r240/maven-fixed,$b/firewall-provider-switch-r240/cache,$b/provider-pair-successor-r261/cache,$b/nm-delegated-lan-r226/maven,$b/network-recovery-r218/cache,$b/network-lan-services-r216/cache,$b/multi-provider-key-r213/cache,$b/nm-native-handback-r137/maven,$b/message-api-r50/maven,$b/nm-owned-services-r297/maven,$HOME/.m2/repository" "$@"
