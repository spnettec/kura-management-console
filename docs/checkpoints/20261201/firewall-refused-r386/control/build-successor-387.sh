#!/bin/bash
# R386: a same-source successor of the r386 package (revision 387) for the package-maintenance test of the scene.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); b=$(dirname "$r"); workspace=$(dirname "$b"); e="$r/evidence/successor-387"; mkdir -p "$e"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH"
rev=$(git -C "$workspace/kura-networking" rev-parse HEAD)
git -C "$workspace/kura-networking" worktree prune
git -C "$workspace/kura-networking" worktree add --detach "$r/networking-source" "$rev" > "$e/networking-worktree.log" 2>&1
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$e/networking-qualifier"
cd "$r/networking-source"
"$r/control/record.sh" build-networking-387 bash "$r/control/maven-networking.sh" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=387 -pl distrib,distrib-firewall -am package
shopt -s nullglob
deb=("$r"/networking-source/distrib/target/deb/kura-networking-*_all.deb)
test "${#deb[@]}" = 1
cp -p "${deb[0]}" "$r/artifacts/networking-r387.deb"
(cd "$r/artifacts" && shasum -a 256 networking-r387.deb > "$e/deb-sha256.txt"); cat "$e/deb-sha256.txt"
git -C "$workspace/kura-networking" worktree remove --force "$r/networking-source"; git -C "$workspace/kura-networking" worktree prune
