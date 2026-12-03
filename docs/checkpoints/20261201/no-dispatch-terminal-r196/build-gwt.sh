#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
base=$(dirname "$r")
workspace=$(dirname "$base")
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH" MAVEN_OPTS=-Xmx1200m
if [[ ! -s "$r/evidence/qualifier" ]]; then date -u '+%Y%m%d%H%M%S' > "$r/evidence/qualifier"; fi
qualifier=$(cat "$r/evidence/qualifier")
java -version > "$r/evidence/java-version.log" 2>&1
mvn -v > "$r/evidence/maven-version.log" 2>&1
mirror="$base/gwt-frozen-r51/control/maven-central-mirror.xml"
tail_repos="$base/gwt-concurrent-history-r182/cache,$base/nm-native-handback-r137/maven,$base/message-api-r50/maven"
m=(mvn -B -o -s "$mirror" "-Dmaven.repo.local=$r/cache" "-Dmaven.repo.local.tail=$tail_repos" "-Dkura.build.qualifier=$qualifier")
phase=${1:?phase required}
if [[ "$phase" == baseline ]]; then
    revision=$(cat "$r/evidence/gwt-baseline")
else
    revision=$(cat "$r/evidence/gwt-revision")
fi
checkout="$r/gwt-$phase"
git -C "$workspace/kura-management-ui" worktree add --detach "$checkout" "$revision" > "$r/evidence/$phase-checkout.log" 2>&1
test "$(git -C "$checkout" rev-parse HEAD)" = "$revision"
args=(clean install)
if [[ "$phase" == baseline ]]; then
    test_source=bundles/org.eclipse.kura.web2.test/src/test/java/org/eclipse/kura/web/server/keybackup/GatewayKeySenderAdmissionTest.java
    cp "$workspace/kura-management-ui/$test_source" "$checkout/$test_source"
    args=(-pl bundles/org.eclipse.kura.web2.test -am -Dtest=GatewayKeySenderAdmissionTest -Dsurefire.failIfNoSpecifiedTests=false clean test)
fi
cd "$checkout"
rc=0
printf '%q ' "${m[@]}" "${args[@]}" > "$r/evidence/$phase.command"
printf '\n' >> "$r/evidence/$phase.command"
"${m[@]}" "${args[@]}" > "$r/evidence/$phase.log" 2>&1 || rc=$?
printf 'gwt-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
tail -15 "$r/evidence/$phase.log"
if [[ "$phase" != baseline ]] && (( rc == 0 )); then
    deb=("$checkout/distrib/target/deb/"*.deb)
    test "${#deb[@]}" = 1 && test -s "${deb[0]}"
    cp -p "${deb[0]}" "$r/artifacts/"
    (cd "$r/artifacts" && shasum -a 256 -- "${deb[0]##*/}") > "$r/evidence/gwt-sha256.txt"
fi
exit "$rc"
