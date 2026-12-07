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
forward=""
if [ -n "$GWT_LOCAL_PORT" ] && [ "$(gw_kind "$gw")" = orb ]; then
    # The host may lack a route to the OrbStack subnet; the SSH control channel still reaches the guest.
    port=$((GWT_LOCAL_PORT + $(gw_index "$gw"))); [ "$port" -gt 1024 ] || die "GWT_LOCAL_PORT 需要非特权端口"
    ssh -o BatchMode=yes -o ExitOnForwardFailure=yes -f -N -L "$port:127.0.0.1:443" "$gw@orb" || die "GWT 转发失败"
    forward=$(pgrep -f -- "-L $port:127.0.0.1:443 $gw@orb" | head -1)
    export GWT_CONNECT="127.0.0.1:$port"
    note "GWT 经 ssh 转发 127.0.0.1:$port → $address:443"
fi
# The Main's HTTPS front answers before its web console registers (Jetty up at +4 s, the console at +9 s after the start);
# a browser that loads /admin/auth in between gets no login form and the step waits for nothing (R391 attempt 1).
# Wait for the login page itself, through the same path the browser will take.
base="${GWT_CONNECT:-$address}"
for attempt in $(seq 1 60); do
    curl --silent --insecure --max-time 5 "https://$base/admin/auth" 2>/dev/null | grep -q 'login-user' && break
    sleep 2
done
curl --silent --insecure --max-time 5 "https://$base/admin/auth" 2>/dev/null | grep -q 'login-user' || die "登录页在 120 秒内没有出现（https://$base/admin/auth）"
note "登录页已就绪 https://$base/admin/auth"
node "$SCRIPT_DIR/enroll-gwt.mjs" > "$work/browser.log" 2>&1
[ -z "$forward" ] || kill "$forward" 2>/dev/null || true
record OK "enroll-$gw" "Kura CSR $(cat "$work/request-id") · $(cat "$work/bind.txt")"
