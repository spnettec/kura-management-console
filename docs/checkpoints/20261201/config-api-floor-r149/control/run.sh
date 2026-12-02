#!/bin/bash
set -euo pipefail
b=$(cd "$1" && pwd)
run="$b/$2"
mkdir "$run"
jdk=${JAVA_HOME:-$(/usr/libexec/java_home -v 21)}
mkdir "$run/classes"
"$jdk/bin/javac" -proc:none -cp "$b/current-core/*" -d "$run/classes" "$b/control/Floor.java"
for phase in cycle cold; do
  code=0
  "$jdk/bin/java" -Xmx320m -cp "$run/classes:$b/current-core/org.eclipse.osgi-3.24.100.jar" Floor "$b" "$run/framework" "$phase" > "$run/$phase.log" 2>&1 || code=$?
  echo "$code" > "$run/$phase.exit"
  tail -8 "$run/$phase.log"
  test "$code" = 0
done
