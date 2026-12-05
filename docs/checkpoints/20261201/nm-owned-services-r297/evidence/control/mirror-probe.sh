set -euo pipefail
umask 077
cd /srv/yofc-r297
port=443
openssl s_client -connect 127.0.0.1:$port -showcerts </dev/null 2>/dev/null | openssl x509 -out probe.pem 2>/dev/null
pin="$(openssl x509 -in probe.pem -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 -w 0)"
c=(curl --silent --show-error --max-time 30 --insecure --pinnedpubkey "sha256//$pin" -b probe.cookie -c probe.cookie)
printf '%s' "$(${"c[@]}" -o probe-login.json -w '%{http_code}' -H 'Content-Type: application/json' --data-binary '{"username":"admin","password":"admin"}' https://127.0.0.1/services/session/v1/login/password)"; echo " login"
token=$(${"c[@]}" https://127.0.0.1/services/session/v1/xsrfToken | python3 -c 'import json,sys; print(json.load(sys.stdin)["xsrfToken"])')
code=$(${"c[@]}" -H "X-XSRF-Token: $token" -o probe-confirmed.json -w '%{http_code}' "https://127.0.0.1/services/configuration/v2/configurableComponents/configurations/org.eclipse.kura.net.admin.NetworkConfigurationService")
echo "confirmed GET $code"; head -c 600 probe-confirmed.json; echo
python3 - <<'PY'
import json
try:
    d=json.load(open('probe-confirmed.json'))
    props=d.get('properties') or d
    keys=[k for k in props if 'dhcpServer4.enabled' in k or k=='net.interfaces']
    print('keys', keys[:8], 'total', len(props))
except Exception as e: print('parse', e)
PY
