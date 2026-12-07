#!/bin/bash
# R377: the Networking successor for the six-component matrix — the release commit 729c661 in a detached worktree,
# the R297 recipe and cache chain, a new build qualifier and revision 377. Tests are skipped: this is a package-
# operation fixture whose source is the release commit itself (R297 ran the 2,292 tests on this source).
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); b=$(dirname "$r"); workspace=$(dirname "$b"); e="$r/evidence"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH"
rev=729c66146d911cda1d5c35573c3cdc13fa49c740
git -C "$workspace/kura-networking" worktree prune
git -C "$workspace/kura-networking" worktree add --detach "$r/networking-source" "$rev" > "$e/networking-worktree.log" 2>&1
test "$(git -C "$r/networking-source" rev-parse HEAD)" = "$rev"
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$e/networking-qualifier"
cd "$r/networking-source"
"$r/control/record.sh" build-networking bash "$r/control/maven-networking.sh" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=377 -Dmaven.test.skip=true -pl distrib -am package
shopt -s nullglob
deb=("$r"/networking-source/distrib/target/deb/kura-networking-*_all.deb)
test "${#deb[@]}" = 1 && test -s "${deb[0]}"
mkdir -p "$r/artifacts"; cp -p "${deb[0]}" "$r/artifacts/networking-r377.deb"
(cd "$r/artifacts" && shasum -a 256 networking-r377.deb > "$e/networking-sha256.txt"); cat "$e/networking-sha256.txt"
echo "=== networking successor built: $(cat "$e/networking-sha256.txt")"
