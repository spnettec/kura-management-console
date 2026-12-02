#!/bin/bash
# Capture the public staging manifest for this request over the VM control channel.
set -euo pipefail
umask 077
. "$(dirname "$0")/e2e-common.sh"
gw=${GWT_GATEWAY:?}
case "$gw" in yofc-gw-[1-4]) ;; *) exit 2;; esac
work="$E2E_ROOT/gw/$gw"
request=$(cat "$work/request-id")
[[ "$request" =~ ^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$ ]]
probe='set -eu
cd "/opt/eclipse/kura/data/management-enrollment/$1/certificates"
test "$(stat -c %s manifest.json)" -le 4096
test "$(sha256sum manifest.json | cut -d\  -f1)" = "$(cat complete)"
base64 -w0 manifest.json'
fetch_manifest() {
    if [ "$(gw_kind "$gw")" = parallels ]; then
        parallels_exec_retry bash -c "$probe" read-staged "$request"
    else
        orb run -m "$gw" -u root bash -c "$probe" read-staged "$request"
    fi
}
fetch_manifest | python3 -B "$SCRIPT_DIR/enrollment_evidence.py" stage "$work" "$gw" "$PKI_DIR/client-ca.pem" --endpoint "$GWT_ENDPOINT"
