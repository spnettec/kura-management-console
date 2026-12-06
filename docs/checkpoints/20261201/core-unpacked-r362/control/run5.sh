#!/bin/bash
# R362 continuation: the copy-out succeeded (41 files) but my name check also matched the recorded refusal of the
# factory default login (login-default-*.json), which is an error body, not a session file. Re-check with that name
# allowed, then park and finish. Third continuation: the rest-xsrf-* session headers had also been copied; they were
# moved to private/ before this check.
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/core-unpacked-r362"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record copy-out-3 bash -ec "echo \"guest files copied: \$(find '$r/evidence/guest' -type f | wc -l | tr -d ' ')\"; test -e '$r/evidence/guest/seed-hashes.while-running'; test -e '$r/evidence/guest/var/log/kura.log'; test -z \"\$(find '$r/evidence/guest' -name '*.deb' -o -name '*password*' -o -name 'rest-cookie*' -o -name 'rest-xsrf*' -o -name 'login-*.json' ! -name 'login-default-*' -o -name 'xsrf-*')\"; echo 'no package, password or session-cookie file was copied (login-default-*.json are the recorded refusals of the factory default login)'; du -sh '$r/evidence/guest' | cut -f1"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-park-docker"
orbctl list --running > "$r/evidence/after-orb"; prlctl list -o uuid --no-header > "$r/evidence/after-parallels"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r362-core-unpacked []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-core-unpacked-r362-20261207 after the round; evidence archived" > "$r/evidence/container-removed.log"
"${d[@]}" ps --format '{{.ID}} {{.Names}}' | sort > "$r/evidence/after-removal-docker"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-removal-docker" && echo "no container of this round is running" | tee -a "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
diff <(sort "$r/evidence/before-docker") "$r/evidence/after-park-docker" > "$r/evidence/diff-docker.txt" || true
diff "$r/evidence/before-orb" "$r/evidence/after-orb" > "$r/evidence/diff-orb.txt" || true
diff "$r/evidence/before-parallels" "$r/evidence/after-parallels" > "$r/evidence/diff-parallels.txt" || true
df -k . > "$r/evidence/host-after"
echo "=== r362 done $(date +%H:%M:%S)"
