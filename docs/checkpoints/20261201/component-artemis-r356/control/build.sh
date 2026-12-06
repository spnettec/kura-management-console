#!/bin/bash
# Successor deb of one component package from its release commit (new qualifier, revision 356).
# Offline first against the two retained caches plus ~/.m2; if that fails, the same command online.
set -uo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); ws=$(cd "$r/../.." && pwd); b=$(dirname "$r")
repo=$1; pkg=$2
out="$r/source/$pkg"; test ! -e "$out" || exit 5
git -C "$ws/$repo" worktree prune
git -C "$ws/$repo" worktree add --detach "$out" HEAD > "$r/evidence/build-$pkg-worktree.log" 2>&1 || exit 3
test -z "$(git -C "$out" status --porcelain)" || exit 4
git -C "$out" rev-parse HEAD > "$r/evidence/build-$pkg-revision"
qualifier=$(date -u '+%Y%m%d%H%M%S'); printf '%s\n' "$qualifier" > "$r/evidence/build-$pkg-qualifier"
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/maven/bin:$PATH"
export MAVEN_OPTS='-Xmx1600m -XX:ActiveProcessorCount=4'
cd "$out"
mirror="$b/gwt-frozen-r51/control/maven-central-mirror.xml"
retained="$b/nm-native-handback-r137/maven,$b/message-api-r50/maven"
# Retained caches first by default. "home-first" puts ~/.m2 ahead of them: it holds the later
# org.eclipse.kura.script.provider that carries org.eclipse.kura.script.wire, which Wires needs.
case "${3:-retained-first}" in retained-first) tails="$retained,$HOME/.m2/repository";; home-first) tails="$HOME/.m2/repository,$retained";; *) exit 6;; esac
common=(-B -s "$mirror" "-Dmaven.repo.local=$r/maven" "-Dmaven.repo.local.tail=$tails" "-Dkura.build.qualifier=$qualifier" -Dpackage.revision=356 -pl distrib -am -DskipTests package)
printf '%q ' mvn "${common[@]}" > "$r/evidence/build-$pkg.command"; printf '\n' >> "$r/evidence/build-$pkg.command"
rc=1
for mode in offline online; do
    extra=(); [ "$mode" = offline ] && extra=(-o)
    rc=0; mvn ${extra[@]+"${extra[@]}"} "${common[@]}" > "$r/evidence/build-$pkg-$mode.log" 2>&1 || rc=$?
    printf 'build-%s-%s\t%s\n' "$pkg" "$mode" "$rc" >> "$r/evidence/exit-codes.tsv"
    [ "$rc" = 0 ] && break
done
[ "$rc" = 0 ] || { tail -12 "$r/evidence/build-$pkg-online.log"; exit 1; }
debs=("$out"/distrib/target/deb/"$pkg"_*_all.deb); [ "${#debs[@]}" = 1 ] || { ls "$out"/distrib/target/deb/ 2>&1; exit 2; }
cp -p "${debs[0]}" "$r/artifacts/$pkg-r356.deb"
shasum -a 256 "$r/artifacts/$pkg-r356.deb" | cut -c1-64 > "$r/evidence/build-$pkg-sha256"
echo "$pkg $(basename "${debs[0]}") $(cut -c1-12 "$r/evidence/build-$pkg-sha256")"
