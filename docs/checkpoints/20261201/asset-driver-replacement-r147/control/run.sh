#!/bin/bash
set -euo pipefail
control=$(cd "$(dirname "$0")" && pwd)
b=${R147_ROOT:-"$(dirname "$control")"}
jdk=${JAVA_HOME:-$(/usr/libexec/java_home -v 21)}
stage=$1
inputs=${2:-"$b/inputs"}
mkdir "$b/$stage"
mkdir "$b/$stage/classes"
"$jdk/bin/javac" -proc:none -cp "$inputs/*" -d "$b/$stage/classes" "$control/Probe.java" "$control/Load.java" "$control/OpcProbe.java"
"$jdk/bin/jar" cfm "$b/$stage/probe.jar" "$control/probe.mf" -C "$b/$stage/classes" r147
cd "$b/$stage"
"$jdk/bin/java" -Xmx300m -cp "classes:$inputs/org.eclipse.osgi-3.24.100.jar" Load "$inputs" "$b/$stage/osgi" "$b/$stage/probe.jar"
