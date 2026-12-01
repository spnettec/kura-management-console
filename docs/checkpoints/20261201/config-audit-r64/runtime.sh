#!/bin/sh
set -eu
b="$PWD/.management-restart-20261201"
export R64_ROOT="$b/config-audit-r64"
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
exec mvn -s "$b/gwt-frozen-r51/control/maven-central-mirror.xml" -Dmaven.repo.local="$b/message-api-r50/maven" -f "$R64_ROOT/source/kura/pom.xml" -Posgi-it -pl :kura-osgi-tests "-Dtest=ConfigurationServiceRuntimeIT#$1" "-Dit.test=ConfigurationServiceRuntimeIT#$1" verify
