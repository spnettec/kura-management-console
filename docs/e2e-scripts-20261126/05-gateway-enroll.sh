#!/bin/bash
# Scheme A: Kura generates the key and CSR; register the public leaf before binding through GWT.
set -euo pipefail
umask 077
. "$(dirname "$0")/e2e-common.sh"
gw="${1:?usage: 05-gateway-enroll.sh <gateway-id>}"
case "$gw" in yofc-gw-[1-4]) ;; *) die "未知网关标识";; esac
work="$E2E_ROOT/gw/$gw"
step "05 网关 ${gw}：方案 A 登记"
mkdir -m 700 "$work" || die "已有登记现场，请核对原请求与回执"
trap 'rc=$?; if [ "$rc" -ne 0 ]; then record FAIL "enroll-$gw" "保留原现场及请求，见 $work"; fi' EXIT
probe=$(cat "$SCRIPT_DIR/vm/vm-gwt-endpoint.sh")
if [ "$(gw_kind "$gw")" = parallels ]; then
    parallels_exec_retry bash -c "$probe" gwt-endpoint "$HOST_IP_PARALLELS" > "$work/endpoint.log"
else
    orb run -m "$gw" -u root bash -c "$probe" gwt-endpoint "$HOST_IP_ORB" > "$work/endpoint.log"
fi
tr -d '\r' < "$work/endpoint.log" | sed -n '/^-----BEGIN CERTIFICATE-----$/,/^-----END CERTIFICATE-----$/p' > "$work/gwt-https.pem"
address=$(tr -d '\r' < "$work/endpoint.log" | sed -n 's/^GWT-ADDRESS //p')
export GWT_GATEWAY="$gw" GWT_WORK="$work" GWT_ADDRESS="$address" GWT_ENDPOINT="$(gw_endpoint "$gw")"
export CONSOLE_REPO CHROME E2E_ROOT
node "$SCRIPT_DIR/enroll-gwt.mjs" > "$work/browser.log" 2>&1
record OK "enroll-$gw" "Kura CSR $(cat "$work/request-id") · $(cat "$work/bind.txt")"
