#!/bin/bash
# Formal Networking + firewall-only packages from the registered commit in a detached worktree (R275 recipe).
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
git -C "$r/../../kura-networking" worktree prune
git -C "$r/../../kura-networking" worktree add --detach "$r/source" HEAD > "$r/evidence/build-worktree.log" 2>&1
test -z "$(git -C "$r/source" status --porcelain)"
git -C "$r/source" log -1 --format='networking %H' > "$r/evidence/lineage"
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$r/evidence/build-qualifier"
cd "$r/source"
cmd=(bash "$r/control/maven.sh" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=334 -DskipTests -pl distrib -am package)
printf '%q ' "${cmd[@]}" > "$r/evidence/build.command"; printf '\n' >> "$r/evidence/build.command"
"$r/control/record.sh" build-networking "${cmd[@]}"
shopt -s nullglob
full=("$r"/source/distrib/target/deb/kura-networking-*_all.deb)
test "${#full[@]}" = 1
mkdir -p "$r/artifacts"; cp -p "${full[0]}" "$r/artifacts/networking-r334.deb"
(cd "$r/artifacts" && shasum -a 256 networking-r334.deb > "$r/evidence/deb-sha256s.txt"); cat "$r/evidence/deb-sha256s.txt"
