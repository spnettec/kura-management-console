#!/bin/bash
set -eu -o pipefail
control=$(cd "$(dirname "$0")" && pwd)
stage=$1
payloads=$2
mkdir "$stage" "$stage/classes"
jdk=${JAVA_HOME:-$(/usr/libexec/java_home -v 21)}
classpath=$(python3 -c 'import os,sys; from pathlib import Path; print(os.pathsep.join(str(p) for p in sorted(Path(sys.argv[1]).rglob("*.jar"))))' "$payloads")
system=$(python3 -c 'import sys; from pathlib import Path; p,=Path(sys.argv[1]).rglob("org.eclipse.osgi-3.24.100.jar"); print(p)' "$payloads/core")
"$jdk/bin/javac" -proc:none -cp "$classpath" -d "$stage/classes" "$control/Load.java" "$control/Probe.java" "$control/OpcWire.java"
"$jdk/bin/jar" cfm "$stage/probe.jar" "$control/probe.mf" -C "$stage/classes" r148
cd "$stage"
"$jdk/bin/java" -Xmx320m -cp "classes:$system" Load "$payloads" "$stage/framework" "$stage/probe.jar"
