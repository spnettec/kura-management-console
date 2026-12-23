#!/bin/sh
# Prepare a dedicated Docker volume without copying a server or manual CA private key.
set -eu
if [ "$#" != 6 ]; then
    echo "Usage: YOFC_JOIN_VOLUME=name $0 HTTPS_ORIGIN GRPC_ENDPOINT SERVER_CA SERVER_CERT AGENT_DEB LOGS_DEB" >&2
    exit 2
fi
: "${YOFC_JOIN_VOLUME:?Set the name of the dedicated join volume}"
here=$(cd "$(dirname "$0")" && pwd)
absolute_file() {
    test -f "$1" || { echo "File not found: $1" >&2; return 1; }
    printf '%s/%s\n' "$(cd "$(dirname "$1")" && pwd)" "$(basename "$1")"
}
ca=$(absolute_file "$3")
cert=$(absolute_file "$4")
agent=$(absolute_file "$5")
logs=$(absolute_file "$6")
# The signing key never enters Docker. Reuse it across releases, even
# if the online join certificate is rotated.
umask 077
case "$YOFC_JOIN_VOLUME" in *[!a-zA-Z0-9_.-]*) echo 'Invalid volume name' >&2; exit 2;; esac
key=${YOFC_AGENT_SIGNING_KEY:-"$HOME/.config/yofc-management/$YOFC_JOIN_VOLUME-agent-release.pem"}
if [ ! -f "$key" ]; then
    mkdir -p "$(dirname "$key")"
    (set -C; openssl ecparam -name prime256v1 -genkey -noout >"$key")
    echo "Back up the Agent signing key at $key" >&2
fi
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
openssl pkey -in "$key" -pubout -out "$stage/agent-update.pem"
openssl dgst -sha256 -sign "$key" -out "$stage/agent.sig" "$agent"
openssl dgst -sha256 -sign "$key" -out "$stage/logs.sig" "$logs"
docker volume inspect "$YOFC_JOIN_VOLUME" >/dev/null 2>&1 || docker volume create "$YOFC_JOIN_VOLUME" >/dev/null
# dpkg-deb -f expands the control archive, including four native maintenance
# hooks (about 24 MiB in the optimized ARM64 build). Keep scratch space bounded.
docker run --rm --network none --read-only --tmpfs /tmp:mode=1777,size=64m \
    -v "$stage:/signature:ro" -v "$YOFC_JOIN_VOLUME:/out" -v "$here/prepare-online-join.py:/prepare.py:ro" \
    -v "$ca:/ca.pem:ro" -v "$cert:/cert.pem:ro" -v "$agent:/agent.deb:ro" -v "$logs:/logs.deb:ro" \
    python:3.12-slim sh -ec '
    if [ -n "$(ls -A /out)" ] && [ ! -f /out/issuer.pem ]; then
        echo "Not an enrollment volume. Refusing to change existing files." >&2; exit 1
    fi
    if [ -f /out/agent-update.pem ] && ! cmp -s /out/agent-update.pem /signature/agent-update.pem; then
        echo "Restore the original Agent signing key before publishing." >&2; exit 1
    fi
    openssl dgst -sha256 -verify /signature/agent-update.pem -signature /signature/agent.sig /agent.deb
    openssl dgst -sha256 -verify /signature/agent-update.pem -signature /signature/logs.sig /logs.deb
    python3 -IB /prepare.py --origin "$1" --endpoint "$2" --server-ca /ca.pem --server-cert /cert.pem \
        --agent /agent.deb --logs /logs.deb --directory /out
    cp /signature/agent-update.pem /signature/agent.sig /signature/logs.sig /out/
    chown 999:999 /out/agent-update.pem /out/agent.sig /out/logs.sig
    chmod 700 /out
    chown 999:999 /out /out/issuer.key /out/issuer.pem /out/release.json /out/server-ca.pem /out/agent.deb /out/logs.deb
    ' sh "$1" "$2"
