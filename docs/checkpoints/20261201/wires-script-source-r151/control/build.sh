#!/bin/bash
set -eu -o pipefail
b=$(cd "$(dirname "$0")/.." && pwd)
workspace=$(cd "$b/../.." && pwd)
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1500m
q=$(date -u +%Y%m%d%H%M%S)
echo "$q" > "$b/evidence/qualifier"
tail="$workspace/.management-restart-20261201/nm-native-handback-r137/maven"
args=(-B "-Dmaven.repo.local=$b/build/cache" "-Dmaven.repo.local.tail=$tail" "-Dkura.build.qualifier=$q")
stage() {
 local name=$1 code=0
 shift
 printf '%q ' "$@" >> "$b/evidence/commands"; echo >> "$b/evidence/commands"
 "$@" > "$b/evidence/$name.log" 2>&1 || code=$?
 echo "$code" > "$b/evidence/$name.exit"
 tail -6 "$b/evidence/$name.log"
 test "$code" = 0
}
stage support mvn "${args[@]}" -f "$b/build/kura/build-support/pom.xml" -Dmaven.test.skip=true clean install
stage core mvn "${args[@]}" -f "$b/build/kura/kura/pom.xml" -Dmaven.test.skip=true clean install
stage deb mvn "${args[@]}" -f "$b/build/kura/kura/distrib/pom.xml" '-Parch-aarch64,!arch-x86_64' -Dmaven.test.skip=true clean install
cp "$b"/build/kura/kura/distrib/kura-core/target/*_arm64.deb "$b/artifacts/"
stage wires mvn "${args[@]}" -f "$b/build/kura-wires/pom.xml" clean install
cp "$b"/build/kura-wires/distrib/target/deb/*.deb "$b"/build/kura-wires/dp/target/*.dp "$b/artifacts/"
