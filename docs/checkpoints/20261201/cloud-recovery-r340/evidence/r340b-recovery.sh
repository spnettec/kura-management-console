#!/usr/bin/env bash
# Raw MQTT three-member stack through the product cloudconnection REST: create, configure, connect, then failure/recovery modes.
set -euo pipefail
umask 077
remote=/srv/yofc-r340b
phase="${1:?phase}"; mode="${2:?mode}"
base=https://127.0.0.1; session=/services/session/v1; cc=/services/cloudconnection/v1
cd "$remote"
test "$(stat -c '%d:%i' /)" = "$(cat root)"
systemctl is-active -q kura
for attempt in $(seq 1 45); do
    if openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$remote/https-$phase.pem" 2>/dev/null; then break; fi
    sleep 2
done
cmp "$remote/https-before.pem" "$remote/https-$phase.pem"
pin="$(openssl x509 -in "$remote/https-$phase.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 -w 0)"
curl_local=(curl --silent --show-error --max-time 40 --insecure --pinnedpubkey "sha256//$pin")
cookie="$remote/rest-cookie-$phase"; header="$remote/rest-xsrf-header-$phase"
status() {
    local label=$1 destination=$2 url=$3; shift 3
    local code; code="$("${curl_local[@]}" -o "$destination" --write-out '%{http_code}' "$@" "$base$url")"
    printf '%s\t%s\n' "$label" "$code" | tee -a "$remote/product-$phase-status.tsv" >&2
    printf '%s' "$code"
}
python3 - "$remote" <<'PY'
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); (d/"product-login-input").write_text(json.dumps({"username": "admin", "password": (d/"fixture-password").read_text().strip()}))
PY
test "$(status login "$remote/product-login-$phase.json" "$session/login/password" -c "$cookie" -H 'Content-Type: application/json' --data-binary "@$remote/product-login-input")" = 200
test "$(status xsrf "$remote/product-xsrf-$phase.json" "$session/xsrfToken" -b "$cookie")" = 200
python3 - "$remote/product-xsrf-$phase.json" > "$header" <<'PY'
import json, sys
print("X-XSRF-Token: " + json.load(open(sys.argv[1]))["xsrfToken"])
PY
auth=(-b "$cookie" -H "@$header"); json=(-H 'Content-Type: application/json')
ep=r340b-raw
printf '{"cloudEndpointPid":"%s"}' "$ep" > "$remote/product-ep-input.json"
show() {
    test "$(status connected "$remote/product-connected-$phase.json" "$cc/cloudEndpoint/isConnected" "${auth[@]}" "${json[@]}" -X POST --data-binary "@$remote/product-ep-input.json")" = 200
    test "$(status instances "$remote/product-instances-$phase.json" "$cc/instances" "${auth[@]}")" = 200
    printf 'isConnected '; cat "$remote/product-connected-$phase.json"; echo
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("instances", [(i.get("kuraServicePid") or i.get("pid"), i.get("cloudConnectionStatus") or i.get("state")) for i in (d.get("instances") or d.get("cloudEndpoints") or d)])' "$remote/product-instances-$phase.json" 2>/dev/null || cat "$remote/product-instances-$phase.json" | cut -c1-400
}
configure() {   # $1 = username, $2 = password, $3 = broker url, $4 = automatic-reconnect
    python3 - "$remote" "$1" "$2" "$3" "${4:-false}" <<'PY'
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); m = dict(l.split('=', 1) for l in (d/"product-stack-members.txt").read_text().split('\n') if '=' in l)
upd = {"configs": [
    {"pid": m["transport"].strip(), "properties": {"broker-url": {"type": "STRING", "value": sys.argv[4]}, "client-id": {"type": "STRING", "value": "r340b-raw-fixture"},
        "keep-alive": {"type": "INTEGER", "value": 31}, "automatic-reconnect": {"type": "BOOLEAN", "value": sys.argv[5] == "true"}, "username": {"type": "STRING", "value": sys.argv[2]}, "password": {"type": "PASSWORD", "value": sys.argv[3]}}},
    {"pid": m["data"].strip(), "properties": {"connect.retry-interval": {"type": "INTEGER", "value": 3}}}], "takeSnapshot": False}
(d/"product-update-input.json").write_text(json.dumps(upd, indent=1))
PY
    test "$(status configure "$remote/product-configure-$phase.json" "$cc/configurations" "${auth[@]}" "${json[@]}" -X PUT --data-binary "@$remote/product-update-input.json")" = 200
}
connect() { local code; code="$(status connect "$remote/product-connect-$phase.json" "$cc/cloudEndpoint/connect" "${auth[@]}" "${json[@]}" -X POST --data-binary "@$remote/product-ep-input.json")"; printf 'connect -> %s %s\n' "$code" "$(head -c 200 "$remote/product-connect-$phase.json")"; test "$code" = 200 || test "$mode" != create; }
disconnect() { status disconnect "$remote/product-disconnect-$phase.json" "$cc/cloudEndpoint/disconnect" "${auth[@]}" "${json[@]}" -X POST --data-binary "@$remote/product-ep-input.json" >/dev/null || true; }
case "$mode" in
create)
    printf '{"cloudConnectionFactoryPid":"org.eclipse.kura.cloudconnection.raw.mqtt.cloud.RawMqttCloudEndpoint","cloudEndpointPid":"%s"}' "$ep" > "$remote/product-create-input.json"
    test "$(status create "$remote/product-create-$phase.json" "$cc/cloudEndpoint" "${auth[@]}" "${json[@]}" -X POST --data-binary "@$remote/product-create-input.json")" = 200
    test "$(status stack-pids "$remote/product-stack-pids-$phase.json" "$cc/cloudEndpoint/stackComponentPids" "${auth[@]}" "${json[@]}" -X POST --data-binary "@$remote/product-create-input.json")" = 200
    python3 - "$remote" "$phase" "$ep" <<'PY'
import json, sys
from pathlib import Path
d, phase, ep = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
pids = json.loads((d/f"product-stack-pids-{phase}.json").read_text())
pids = pids.get("pids", pids) if isinstance(pids, dict) else pids
transport = [p for p in pids if "MqttDataTransport" in p]; data = [p for p in pids if "DataService" in p]
assert len(transport) == 1 and len(data) == 1, pids
(d/"product-stack-members.txt").write_text("transport=%s\ndata=%s\nendpoint=%s\n" % (transport[0], data[0], ep))
PY
    cat "$remote/product-stack-members.txt"
    configure r340user r340pass mqtt://127.0.0.1:28385/
    connect; sleep 4; show ;;
creds-bad) configure r340user wrong-password mqtt://127.0.0.1:28385/ "${4:-false}"; disconnect || true; connect; sleep 6; show ;;
creds-good) configure r340user r340pass mqtt://127.0.0.1:28385/ "${4:-false}"; disconnect || true; connect; sleep 4; show ;;
url-bad) configure r340user r340pass mqtt://127.0.0.1:1/ "${4:-false}"; disconnect || true; connect; sleep 6; show ;;
url-good) configure r340user r340pass mqtt://127.0.0.1:28385/ "${4:-false}"; disconnect || true; connect; sleep 4; show ;;
status) show ;;
*) exit 2 ;;
esac
