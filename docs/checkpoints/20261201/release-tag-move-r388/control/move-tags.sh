#!/bin/bash
# R388: moves the release tag of kura-networking to 3b40be2 (R386: a refused boot restore leaves the gateway open and
# records why) and of kura-management-agent to 23508ca (R335 package; R387: the agent starts and runs without Kura's
# Networking) - the user's decisions of 2026-12-08 - and pushes the two tags to the fork `heyoulin` only (the upstream
# `origin` of kura-networking does not carry this tag; kura-management-agent has no upstream). Every step's output is
# kept under evidence/.
set -euo pipefail
umask 077
workspace=/Users/heyoulin/iot-kura-develop/git
r="$workspace/.management-restart-20261201/release-tag-move-r388"; e="$r/evidence"; a="$workspace/.management-restart-20261201"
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
test "$(git -C "$workspace/kura-networking" rev-parse HEAD)" = 3b40be29216f284e3d10f9bc8361305f4b711a97
test "$(git -C "$workspace/kura-management-agent" rev-parse HEAD)" = 23508cac83e678c2b5d32f1b9d6f611d82814b7b
test -z "$(git -C "$workspace/kura-networking" status --short)"; test -z "$(git -C "$workspace/kura-management-agent" status --short)"
test "$(git -C "$workspace/kura-networking" rev-parse "$tag^{commit}")" = 5f8d68f86163e27791d58cfd80fcd79e92f9502d
test "$(git -C "$workspace/kura-management-agent" rev-parse "$tag^{commit}")" = 017f79922f0fc1244cb0e2ec28c969514d696f4f
step fetch-networking git -C "$workspace/kura-networking" fetch heyoulin heyoulin-kura
step fetch-agent git -C "$workspace/kura-management-agent" fetch heyoulin heyoulin-kura
test "$(git -C "$workspace/kura-networking" rev-list --count HEAD..heyoulin/heyoulin-kura)" = 0
test "$(git -C "$workspace/kura-management-agent" rev-list --count HEAD..heyoulin/heyoulin-kura)" = 0
step deb-sha256 shasum -a 256 "$a/firewall-refused-r386/artifacts/networking-r386.deb" "$a/firewall-disposition-r380/artifacts/networking-r380.deb" \
    "$a/eth-adoption-r335/artifacts-r335/agent-deb/kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb" "$a/nm-handover-diagnostic-r288/artifacts-r289/agent-deb/kura-management-agent_0.1.0~r289.017f799-1_arm64.deb"
step compare-networking python3 "$r/control/deb-compare.py" "$a/firewall-refused-r386/artifacts/networking-r386.deb" "$a/firewall-disposition-r380/artifacts/networking-r380.deb" "$e/networking-deb-compare.txt"
step compare-agent python3 "$r/control/deb-compare.py" "$a/eth-adoption-r335/artifacts-r335/agent-deb/kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb" "$a/nm-handover-diagnostic-r288/artifacts-r289/agent-deb/kura-management-agent_0.1.0~r289.017f799-1_arm64.deb" "$e/agent-deb-compare.txt"
step tag-networking git -C "$workspace/kura-networking" tag -f -a "$tag" 3b40be29216f284e3d10f9bc8361305f4b711a97 -m "YOFC Kura Networking $tag: moved 2026-12-08 to 3b40be2 - a boot whose site rules could not be restored is left open and the refusal is recorded instead of closing the gateway (R386, user decision); the Root dispositions for a pending restore are kept (R380); verified on the release set (R386, R387)"
step tag-agent git -C "$workspace/kura-management-agent" tag -f -a "$tag" 23508cac83e678c2b5d32f1b9d6f611d82814b7b -m "YOFC Kura Management Agent $tag: moved 2026-12-08 to 23508ca - the removal allowance recognises the firewall-ordered Core Networking drop-in, so the agent starts and runs without Kura's Networking package (R387, user decision); a virtual Ethernet link is adopted as the ETHERNET role backend (R335); refusals name their cause (R334); package 0.1.0~r335.23508ca-1 (R335)"
test "$(git -C "$workspace/kura-networking" rev-parse "$tag^{commit}")" = 3b40be29216f284e3d10f9bc8361305f4b711a97
test "$(git -C "$workspace/kura-management-agent" rev-parse "$tag^{commit}")" = 23508cac83e678c2b5d32f1b9d6f611d82814b7b
step push-networking git -C "$workspace/kura-networking" push --force heyoulin "refs/tags/$tag"
step push-agent git -C "$workspace/kura-management-agent" push --force heyoulin "refs/tags/$tag"
step remote-networking git -C "$workspace/kura-networking" ls-remote --tags heyoulin "$tag" "$tag^{}"
step remote-agent git -C "$workspace/kura-management-agent" ls-remote --tags heyoulin "$tag" "$tag^{}"
step upstream-networking git -C "$workspace/kura-networking" ls-remote --tags origin "$tag"
for repo in kura kura-networking kura-management-agent kura-management-ui kura-deployment kura-wires kura-management-console; do show "$repo" after; done
echo "=== tags moved and pushed to the fork"
