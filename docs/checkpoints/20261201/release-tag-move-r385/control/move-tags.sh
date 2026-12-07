#!/bin/bash
# R385: moves the release tag of kura to 1a23894fa9 (R379) and of kura-networking to 5f8d68f (R380) - the user's
# decision of 2026-12-08 ("要移") - and pushes the two tags to the fork `heyoulin` only (the upstreams `origin` do not
# carry this tag). Every step's output is kept under evidence/.
set -euo pipefail
umask 077
workspace=/Users/heyoulin/iot-kura-develop/git
r="$workspace/.management-restart-20261201/release-tag-move-r385"; e="$r/evidence"
tag=v2026.12.0-yofc
step() { name=$1; shift; rc=0; "$@" > "$e/$name.log" 2>&1 || rc=$?; printf '%s\t%s\n' "$name" "$rc" >> "$e/exit-codes.tsv"; echo "$name exit $rc"; return "$rc"; }
show() { # repository, label
    repo=$1; label=$2
    { echo "repository $repo ($label)"; echo "tag object: $(git -C "$workspace/$repo" rev-parse "$tag")"; echo "tag type: $(git -C "$workspace/$repo" cat-file -t "$tag")";
      echo "tag commit: $(git -C "$workspace/$repo" rev-parse "$tag^{commit}")"; echo "HEAD: $(git -C "$workspace/$repo" rev-parse HEAD)"; echo "dirty: $(git -C "$workspace/$repo" status --short | wc -l | tr -d ' ')";
      echo "tagger/date:"; git -C "$workspace/$repo" for-each-ref "refs/tags/$tag" --format='%(taggername) %(taggerdate:iso8601) %(objectname)'; echo; } >> "$e/tag-objects.txt"
}
: > "$e/tag-objects.txt"
for repo in kura kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-management-console; do show "$repo" before; done
test "$(git -C "$workspace/kura" rev-parse HEAD)" = 1a23894fa9157b809fbe60a3d2e139d47ef68e6d
test "$(git -C "$workspace/kura-networking" rev-parse HEAD)" = 5f8d68f86163e27791d58cfd80fcd79e92f9502d
test -z "$(git -C "$workspace/kura" status --short)"; test -z "$(git -C "$workspace/kura-networking" status --short)"
test "$(git -C "$workspace/kura" rev-parse "$tag^{commit}")" = 9b62139d88609a667d60f661d5be66bef8db03c2
test "$(git -C "$workspace/kura-networking" rev-parse "$tag^{commit}")" = 729c66146d911cda1d5c35573c3cdc13fa49c740
step fetch-kura git -C "$workspace/kura" fetch heyoulin heyoulin-kura
step fetch-networking git -C "$workspace/kura-networking" fetch heyoulin heyoulin-kura
test "$(git -C "$workspace/kura" rev-list --count HEAD..heyoulin/heyoulin-kura)" = 0
test "$(git -C "$workspace/kura-networking" rev-list --count HEAD..heyoulin/heyoulin-kura)" = 0
step tag-kura git -C "$workspace/kura" tag -f -a "$tag" 1a23894fa9157b809fbe60a3d2e139d47ef68e6d -m "YOFC Kura $tag: moved 2026-12-08 to 1a23894fa9 - the configuration write path refuses an update for a pid without a definition and waits for a self-configuring component to take its update (R379); candidate release set verified fresh-install and cold boot (R384)"
step tag-networking git -C "$workspace/kura-networking" tag -f -a "$tag" 5f8d68f86163e27791d58cfd80fcd79e92f9502d -m "YOFC Kura Networking $tag: moved 2026-12-08 to 5f8d68f - a refused boot restore leaves the gateway closed and Root can end a pending restore (R380); an unreadable firewall row keeps the rules in effect (R344); the unset prefix of an address family is accepted (R336)"
test "$(git -C "$workspace/kura" rev-parse "$tag^{commit}")" = 1a23894fa9157b809fbe60a3d2e139d47ef68e6d
test "$(git -C "$workspace/kura-networking" rev-parse "$tag^{commit}")" = 5f8d68f86163e27791d58cfd80fcd79e92f9502d
step push-kura git -C "$workspace/kura" push --force heyoulin "refs/tags/$tag"
step push-networking git -C "$workspace/kura-networking" push --force heyoulin "refs/tags/$tag"
step remote-kura git -C "$workspace/kura" ls-remote --tags heyoulin "$tag" "$tag^{}"
step remote-networking git -C "$workspace/kura-networking" ls-remote --tags heyoulin "$tag" "$tag^{}"
step upstream-kura git -C "$workspace/kura" ls-remote --tags origin "$tag"
step upstream-networking git -C "$workspace/kura-networking" ls-remote --tags origin "$tag"
for repo in kura kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-management-console; do show "$repo" after; done
echo "=== tags moved and pushed to the fork"
