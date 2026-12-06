#!/usr/bin/env bash
# Log in to the Core REST on this host, optionally PUT one prepared request to the generic configuration route, read back.
set -euo pipefail
umask 077
remote=/srv/yofc-r348
phase="${1:?phase required}"; request="${2:-}"
test "$(stat -c '%d:%i' /)" = "$(cat "$remote/root")"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$remote/machine.sha256")"
systemctl is-active -q kura.service
pid="$(systemctl show -p MainPID --value kura.service)"; test "$pid" -gt 1
for attempt in $(seq 1 60); do
  if openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$remote/https-$phase.pem" 2>/dev/null; then break; fi; sleep 2
done
if test "$phase" != before; then cmp "$remote/https-before.pem" "$remote/https-$phase.pem"; fi
ss -ltnp '( sport = :443 )' | grep -F "pid=$pid,"
pin="$(openssl x509 -in "$remote/https-$phase.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 -w 0)"
c=(curl --silent --show-error --max-time 40 --insecure --pinnedpubkey "sha256//$pin")
s=/services/session/v1; cookie="$remote/rest-cookie-$phase"; header="$remote/rest-xsrf-header-$phase"
st() { local l=$1 d=$2 u=$3 s; shift 3; s="$("${c[@]}" -o "$d" --write-out '%{http_code}' "$@" "https://127.0.0.1$u")"; printf '%s\t%s\n' "$l" "$s" >&2; printf '%s' "$s"; }
test "$(st gwt "$remote/gwt-$phase.html" /)" = 404
python3 - "$remote" <<'PY'
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); p = d / 'fixture-password'
(d / 'rest-login-input').write_text(json.dumps({"username": "admin", "password": p.read_text().strip() if p.exists() else "admin"}))
PY
test "$(st password-login "$remote/rest-login-$phase.json" "$s/login/password" -c "$cookie" -H 'Content-Type: application/json' --data-binary "@$remote/rest-login-input")" = 200
xsrf() { test "$(st xsrf "$remote/rest-xsrf-$phase.json" "$s/xsrfToken" -b "$cookie")" = 200
  python3 -c 'import json,sys; print("X-XSRF-Token: " + json.load(open(sys.argv[1]))["xsrfToken"])' "$remote/rest-xsrf-$phase.json" > "$header"; }
xsrf
if test "$phase" = before && python3 -c 'import json,sys; sys.exit(not json.load(open(sys.argv[1]))["passwordChangeNeeded"])' "$remote/rest-login-before.json"; then
  test ! -e "$remote/fixture-password"
  python3 - "$remote" <<'PY'
import json, secrets, sys
from pathlib import Path
d = Path(sys.argv[1]); pw = "FixtureB7!" + secrets.token_urlsafe(24)
(d / 'fixture-password').write_text(pw); (d / 'rest-update-password-input').write_text(json.dumps({"currentPassword": "admin", "newPassword": pw}))
PY
  test "$(st first-password-change "$remote/rest-updated-$phase.json" "$s/changePassword" -b "$cookie" -c "$cookie" -H "@$header" -H 'Content-Type: application/json' --data-binary "@$remote/rest-update-password-input")" = 204
  xsrf
fi
auth=(-b "$cookie" -H "@$header")
cfg=/services/configuration/v2/configurableComponents/configurations
if test -n "$request"; then
  test "$(st "put-$phase" "$remote/write-$phase.json" "$cfg/_update" "${auth[@]}" -X PUT -H 'Content-Type: application/json' --data-binary "@$remote/$request")" = 200
fi
test "$(st "get-$phase" "$remote/read-$phase.json" "$cfg" "${auth[@]}")" = 200
