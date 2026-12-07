#!/bin/bash
# Runs the module tests three times: with the fix, with the fix temporarily reverted (the new test must fail), and
# with the fix again. The revert/restore is done with git stash on the one main-source file.
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd); record() { "$r/control/record.sh" "$@"; }
cd /Users/heyoulin/iot-kura-develop/git/kura
sfx=${1:--2}
file=kura/org.eclipse.kura.core.configuration/src/main/java/org/eclipse/kura/core/configuration/ComponentMetaTypeBundleTracker.java
cp "$file" "$r/evidence/ComponentMetaTypeBundleTracker.with-fix.java"
record module-tests-with-fix"$sfx" bash "$r/control/maven.sh" -f kura/pom.xml -pl org.eclipse.kura.core.configuration test
cp "$file" "$r/evidence/ComponentMetaTypeBundleTracker.with-fix.java"
git show HEAD:"$file" > "$file"
git diff --quiet -- "$file" && echo "the tracker is at HEAD (fix removed) for the second run"
record module-tests-without-fix"$sfx" bash "$r/control/maven.sh" -f kura/pom.xml -pl org.eclipse.kura.core.configuration -Dtest=LazyBundleMetadataTest -Dsurefire.failIfNoSpecifiedTests=false test || true
cp "$r/evidence/ComponentMetaTypeBundleTracker.with-fix.java" "$file"
cmp "$file" "$r/evidence/ComponentMetaTypeBundleTracker.with-fix.java" && echo "the fix is back for the third run"
record module-tests-with-fix-again"$sfx" bash "$r/control/maven.sh" -f kura/pom.xml -pl org.eclipse.kura.core.configuration -Dtest=LazyBundleMetadataTest -Dsurefire.failIfNoSpecifiedTests=false test
