#!/bin/sh
set -eu
base="$PWD/.management-restart-20261201"
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
exec mvn -s "$base/gwt-frozen-r51/control/maven-central-mirror.xml" -Dmaven.repo.local="$base/message-api-r50/maven" -f "$base/config-audit-r64/source/kura/pom.xml" -pl :org.eclipse.kura.core.configuration "$@" test
