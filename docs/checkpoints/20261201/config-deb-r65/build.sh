#!/bin/bash
set -eu
r=$(cd "$(dirname "$0")/.." && pwd)
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:$PATH"
export KURA_MAVEN_REPO="$r/maven" KURA_DEV_HOME="$r/private/dev-runtime" KURA_BUILD_QUALIFIER=202612010833
export MAVEN_OPTS="-Xmx1536m" BUILD_DOCKER=0 RUN_TESTS=0 RUN_IT=0
umask 022
cd "$r/source/kura"
exec ./build-all.sh -o -s "$r/../message-api-r50/control/maven-central-mirror.xml"
