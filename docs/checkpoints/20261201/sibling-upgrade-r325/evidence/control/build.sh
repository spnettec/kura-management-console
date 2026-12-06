#!/bin/bash
# Successor deb of one sibling from the same registered commit (new qualifier, revision 325), built with that
# package's own scene recipe (detached worktree + its offline Maven cache).
set -euo pipefail
umask 077
b=$(cd "$(dirname "$0")/../.." && pwd); r="$b/sibling-upgrade-r325"
scene=$1; repo=$2; pkg=$3
src="$b/$scene"; out="$r/source-$pkg"; test ! -e "$out"
git -C "$b/../$repo" worktree prune
git -C "$b/../$repo" worktree add --detach "$out" HEAD > "$r/evidence/build-$pkg-worktree.log" 2>&1
test -z "$(git -C "$out" status --porcelain)"
git -C "$out" rev-parse HEAD > "$r/evidence/build-$pkg-revision"
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$r/evidence/build-$pkg-qualifier"
cd "$out"
cmd=(bash "$src/control/maven.sh" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=325 -pl distrib -am -DskipTests package)
printf '%q ' "${cmd[@]}" > "$r/evidence/build-$pkg.command"
rc=0; "${cmd[@]}" > "$r/evidence/build-$pkg.log" 2>&1 || rc=$?
printf 'build-%s\t%s\n' "$pkg" "$rc" >> "$r/evidence/exit-codes.tsv"; test "$rc" = 0
debs=("$out"/distrib/target/deb/"$pkg"_*_all.deb); test "${#debs[@]}" = 1
cp -p "${debs[0]}" "$r/artifacts/$pkg-r325.deb"
sha256sum "$r/artifacts/$pkg-r325.deb" | cut -c1-64 > "$r/evidence/build-$pkg-sha256"
echo "$pkg $(basename "${debs[0]}") $(cat "$r/evidence/build-$pkg-sha256" | cut -c1-12)"
