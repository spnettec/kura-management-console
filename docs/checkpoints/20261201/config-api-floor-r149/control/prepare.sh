#!/bin/bash
set -euo pipefail
# Run from the 18-repository workspace, passing a new verification directory.
workspace=$(pwd -P)
base="$workspace/.management-restart-20261201"
control=$(cd "$(dirname "$0")" && pwd)
mkdir "$1"
b=$(cd "$1" && pwd)
mkdir "$b"/{current-core,agent,artifacts,cache,clients}
core=("$base"/wires-script-source-r151/artifacts/*_arm64.deb)
agent=("$base"/nm-companion-removal-r144b/agent-deb/*.deb)
test "$(shasum -a 256 "${core[0]}" | awk '{print $1}')" = 3d815b2fe6fd7b01081ece311265b55880cede4e1777aa81428e998461e44c0d
test "$(shasum -a 256 "${agent[0]}" | awk '{print $1}')" = df83d7c9b07a849208c6a3f6ef181dad68d5130ff5367c3d71a1a027f360e51c
python3 "$control/extract.py" "${core[0]}" "$b/current-core" > "$b/core.tsv"
ar -p "${agent[0]}" data.tar.zst | tar -xOf - ./usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar > "$b/agent/bridge.jar"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH"
historical() {
    local label=$1 rev=$2 qualifier=$3
    mkdir "$b/$label"
    git -C "$workspace/kura" archive "$rev" -- build-support kura/org.eclipse.kura.api | tar -xf - -C "$b/$label"
    mvn -B -o "-Dmaven.repo.local=$b/cache" "-Dmaven.repo.local.tail=$base/nm-native-handback-r137/maven" \
        "-Dkura.build.qualifier=$qualifier" -Dmaven.test.skip=true -f "$b/$label/kura/org.eclipse.kura.api/pom.xml" clean package > "$b/$label.log" 2>&1
    cp "$b/$label"/kura/org.eclipse.kura.api/target/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar "$b/artifacts/$label.jar"
}
historical api12 b7f72c0e64c44156dd4b00783526871281ad096b 202610291200
historical api18 ec8e7d8ae4b86188ae9a6d953853877a32aaeb55 202612030149
cp "$base"/config-api-r61/artifacts/consumer{12,18}.jar "$b/clients/"
mkdir "$b/control"
cp "$control"/*.java "$b/control/"
bash "$control/compile.sh" "$b"
bash "$control/run.sh" "$b" full
