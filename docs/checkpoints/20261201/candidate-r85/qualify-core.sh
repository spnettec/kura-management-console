#!/bin/bash
set -euo pipefail
r="$PWD/.management-restart-20261201/candidate-r85"
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/maven/bin:$PATH"
export MAVEN_OPTS="-Xmx1800m -XX:ActiveProcessorCount=4"
mvn=/opt/homebrew/opt/maven/bin/mvn
qualified=202612010833
properties=(-B -o "-Dmaven.repo.local=$r/maven" "-Dkura.build.qualifier=$qualified" -Dmaven.test.skip=true)
core="$r/source/kura/kura"
"$mvn" "${properties[@]}" -f "$core/pom.xml" -pl :org.eclipse.kura.api,:org.eclipse.kura.core.configuration,:org.eclipse.kura.core.crypto,:org.eclipse.kura.xml.marshaller.unmarshaller.provider clean install > "$r/evidence/core-qualify-jars.log" 2>&1
echo 0 > "$r/evidence/core-qualify-jars.exit"
"$mvn" "${properties[@]}" -f "$core/tools/kura-offline-recovery/pom.xml" clean install > "$r/evidence/core-qualify-offline.log" 2>&1
echo 0 > "$r/evidence/core-qualify-offline.exit"
export KURA_PUBLISHED_GENERATION_PREDECESSORS="$r/predecessors/r65.json:$r/predecessors/r66.json:$r/predecessors/release-r67.json"
rc=0
"$mvn" "${properties[@]}" -f "$core/distrib/pom.xml" -pl :gateway -Parch-aarch64,!arch-x86_64 clean package > "$r/evidence/core-qualify-package.log" 2>&1 || rc=$?
echo "$rc" > "$r/evidence/core-qualify-package.exit"
exit "$rc"
