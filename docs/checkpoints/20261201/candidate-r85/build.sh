#!/bin/bash
set -euo pipefail
root="$PWD"
r="$root/.management-restart-20261201/candidate-r85"
prior="$root/.management-restart-20261201/release-r37"
stage_rc() { local status=0 name="$1"; shift; "$@" > "$r/evidence/$name.log" 2>&1 || status=$?; printf '%s\n' "$status" > "$r/evidence/$name.exit"; return "$status"; }
export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/maven/bin:$PATH"
export KURA_DEV_HOME="$r/dev" KURA_MAVEN_REPO="$r/maven"
export BUILD_DOCKER=0 RUN_TESTS=0 RUN_IT=0
export KURA_BUILD_QUALIFIER="$(date -u +%Y%m%d%H%M)"
export MVN=/opt/homebrew/opt/maven/bin/mvn
export MAVEN_OPTS="-Xmx1800m -XX:ActiveProcessorCount=4"
{
 java -version
 "$MVN" -version
 printf 'qualifier=%s\n' "$KURA_BUILD_QUALIFIER"
} > "$r/evidence/toolchain.txt" 2>&1
printf '%s\n' "$KURA_BUILD_QUALIFIER" > "$r/evidence/qualifier"
if [ -d "$r/maven" ]; then
    test "$(cat "$r/evidence/cache-copy.exit")" = 0
else
    stage_rc cache-copy cp -cR "$prior/maven" "$r/maven"
fi
printf 'repository\tbranch\tcommit\tworking_tree\n' > "$r/evidence/lineage.tsv"
while IFS=$'\t' read -r repo _; do
    [ "$repo" != repository ] || continue
    branch=$(git -C "$root/$repo" branch --show-current)
    commit=$(git -C "$root/$repo" rev-parse HEAD)
    test "$branch" = heyoulin-kura
    test -z "$(git -C "$root/$repo" status --porcelain --untracked-files=no)"
    git -C "$root/$repo" ls-files --others --exclude-standard > "$r/evidence/$repo.untracked"
    if [ ! -d "$r/source/$repo/.git" ]; then
        git -c advice.detachedHead=false clone -q --no-checkout --local "$root/$repo" "$r/source/$repo"
        git -c advice.detachedHead=false -C "$r/source/$repo" checkout -q --detach "$commit"
    fi
    test "$(git -C "$r/source/$repo" rev-parse HEAD)" = "$commit"
    test -z "$(git -C "$r/source/$repo" status --porcelain)"
    printf '%s\t%s\t%s\tclean isolated checkout\n' "$repo" "$branch" "$commit" >> "$r/evidence/lineage.tsv"
done < "$prior/evidence/source-lineage.tsv"
test "$(wc -l < "$r/evidence/lineage.tsv" | xargs)" = 19
# Remove only fork-owned snapshot cache entries from this disposable copy.
python3 - "$r/maven/org/apache/plc4x" <<'PY'
import pathlib, shutil, sys
root=pathlib.Path(sys.argv[1])
assert root.is_dir() and root.name=='plc4x' and root.parent.name=='apache'
for child in sorted(root.glob('*/*-SNAPSHOT')):
    if child.is_dir() and not child.is_symlink():
        print(child.relative_to(root))
        shutil.rmtree(child)
PY
cd "$r/source/plc4x-yofc"
stage_rc plc4x "$MVN" -B "-Dmaven.repo.local=$r/maven" -Pwith-java -pl '!website' -DskipTests install
cd "$r/source/kura"
stage_rc build-all bash ./build-all.sh
