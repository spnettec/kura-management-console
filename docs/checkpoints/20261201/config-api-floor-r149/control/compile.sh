#!/bin/bash
set -eu -o pipefail
b=$1
control=$(cd "$(dirname "$0")" && pwd)
jdk=${JAVA_HOME:-$(/usr/libexec/java_home -v 21)}
mkdir -p "$b/classes" "$b/clients"
"$jdk/bin/javac" -proc:none -cp "$b/current-core/*" -d "$b/classes" "$control/Floor.java" "$control/Raw.java" "$control/Observer.java"
for item in writer.a writer.b observer; do
  type=Raw
  [ "$item" != observer ] || type=Observer
  printf 'Manifest-Version: 1.0\nBundle-ManifestVersion: 2\nBundle-SymbolicName: r149.%s\nBundle-Version: 1.0.0\nImport-Package: org.osgi.framework,org.osgi.service.cm\n' "$item" > "$b/classes/$item.mf"
  "$jdk/bin/jar" cfm "$b/clients/$item.jar" "$b/classes/$item.mf" -C "$b/classes" "r149/$type.class"
done
