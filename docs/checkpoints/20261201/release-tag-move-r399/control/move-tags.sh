#!/bin/bash
# R399: moves the release tag of kura (Core) to 995be9ce0b - the user's decision of 2026-12-08 ("需要移"): with the
# staged recovery input path usable on a fresh gateway (R392-R396), the candidate Core having passed the four-gateway
# final verification (R397) - and pushes the tag to the fork `heyoulin` only (the upstream `origin` does not carry this
# tag). Every step's output is kept under evidence/.
set -euo pipefail
umask 077
workspace=/Users/heyoulin/iot-kura-develop/git
r="$workspace/.management-restart-20261201/release-tag-move-r399"; e="$r/evidence"; a="$workspace/.management-restart-20261201"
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
test "$(git -C "$workspace/kura" rev-parse HEAD)" = 995be9ce0b28faa2496b8035b69e47a5eafa9e24
test -z "$(git -C "$workspace/kura" status --short)"
test "$(git -C "$workspace/kura" rev-parse "$tag^{commit}")" = 1a23894fa9157b809fbe60a3d2e139d47ef68e6d
step fetch-kura git -C "$workspace/kura" fetch heyoulin heyoulin-kura
test "$(git -C "$workspace/kura" rev-list --count HEAD..heyoulin/heyoulin-kura)" = 0
step deb-sha256 shasum -a 256 "$a/recovery-input-unit-r396/artifacts/kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb" "$a/undefined-pid-r379/artifacts/kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb"
step tag-kura git -C "$workspace/kura" tag -f -a "$tag" 995be9ce0b28faa2496b8035b69e47a5eafa9e24 -m "YOFC Kura Core $tag: moved 2026-12-08 to 995be9ce0b - the recovery input service starts before its spool exists and owns its state directory, an un-granted request is FORBIDDEN instead of UNKNOWN, and kura-recovery-main stays as released (R392-R396); the candidate passed the four-gateway final verification (R397)"
test "$(git -C "$workspace/kura" rev-parse "$tag^{commit}")" = 995be9ce0b28faa2496b8035b69e47a5eafa9e24
step push-kura git -C "$workspace/kura" push --force heyoulin "refs/tags/$tag"
step remote-kura git -C "$workspace/kura" ls-remote --tags heyoulin "$tag" "$tag^{}"
step upstream-kura git -C "$workspace/kura" ls-remote --tags origin "$tag"
for repo in kura kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-management-console; do show "$repo" after; done
echo "=== tag moved and pushed to the fork"
