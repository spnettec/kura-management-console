#!/usr/bin/env bash
set -euo pipefail
umask 077

remote=/srv/yofc-r277
main=kura.service
base=https://127.0.0.1
phase="${1:?phase required}"
test "$(stat -c '%d:%i' /)" = "$(cat "$remote/root")"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f 1)" = "$(cut -d' ' -f1 "$remote/machine.sha256")"
case "$phase" in before|ready|fresh|ports|after|cold|reject|change|disable|rollback|plain|masq|withdraw|r303lan) ;; *) exit 2 ;; esac
systemctl is-active -q "$main"
pid="$(systemctl show -p MainPID --value "$main")"
test "$pid" -gt 1

# The fixture's listener is private to this new machine. Record and pin its
# certificate key before using the expected fixture authentication.
for attempt in $(seq 1 45); do
    if openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null |
      openssl x509 -out "$remote/https-$phase.pem" 2>/dev/null; then
        break
    fi
    sleep 2
done
openssl x509 -in "$remote/https-$phase.pem" -noout -fingerprint -sha256
ss -ltnp '( sport = :443 )' | grep -F "pid=$pid,"
pin="$(openssl x509 -in "$remote/https-$phase.pem" -pubkey -noout |
    openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 -w 0)"
if test "$phase" != before; then
    cmp "$remote/https-before.pem" "$remote/https-$phase.pem"
fi

curl_local=(curl --silent --show-error --max-time 40 --insecure --pinnedpubkey "sha256//$pin")
session=/services/session/v1
cookie="$remote/rest-cookie-$phase"
header="$remote/rest-xsrf-header-$phase"

curl_status() {
    local label="$1" destination="$2" url="$3" status
    shift 3
    status="$("${curl_local[@]}" -o "$destination" --write-out '%{http_code}' "$@" "$base$url")"
    printf '%s\t%s\n' "$label" "$status" >&2
    printf '%s\n' "$status"
}

gwt="$(curl_status gwt "$remote/gwt-$phase.html" /)"
test "$gwt" = 200 || test "$gwt" = 302

python3 - "$remote" <<'PY'
import json
from pathlib import Path
import sys

directory = Path(sys.argv[1])
password = directory / "fixture-password"
value = password.read_text().strip() if password.exists() else "admin"
(directory / "rest-login-input").write_text(json.dumps({"username": "admin", "password": value}))
PY
status="$(curl_status password-login "$remote/rest-login-$phase.json" "$session/login/password" \
    -c "$cookie" -H 'Content-Type: application/json' --data-binary "@$remote/rest-login-input")"
test "$status" = 200

read_xsrf() {
    status="$(curl_status xsrf "$remote/rest-xsrf-$phase.json" "$session/xsrfToken" -b "$cookie")"
    test "$status" = 200
    python3 - "$remote/rest-xsrf-$phase.json" > "$header" <<'PY'
import json
from pathlib import Path
import sys
print("X-XSRF-Token: " + json.loads(Path(sys.argv[1]).read_text())["xsrfToken"])
PY
}
read_xsrf
if python3 -c 'import json,sys; sys.exit(not json.load(open(sys.argv[1]))["passwordChangeNeeded"])' \
        "$remote/rest-login-$phase.json"; then
    test "$phase" = before
    test ! -e "$remote/fixture-password"
    python3 - "$remote" <<'PY'
import json
from pathlib import Path
import secrets
import sys

directory = Path(sys.argv[1])
password = "FixtureA9!" + secrets.token_urlsafe(24)
(directory / "fixture-password").write_text(password)
(directory / "rest-update-password-input").write_text(
    json.dumps({"currentPassword": "admin", "newPassword": password}))
PY
    status="$(curl_status first-password-change "$remote/rest-updated-$phase.json" "$session/changePassword" \
        -b "$cookie" -c "$cookie" -H "@$header" -H 'Content-Type: application/json' \
        --data-binary "@$remote/rest-update-password-input")"
    test "$status" = 204 || test "$status" = 200
    read_xsrf
fi
auth=(-b "$cookie" -H "@$header")
route=/services/networkConfiguration/v1/configurableComponents/configurations
if test "$phase" = rollback; then
    snaps=/services/configuration/v2/snapshots
    test "$(curl_status list-originals "$remote/rollback-snapshot-list.json" "$snaps" "${auth[@]}")" = 200
    test "$(curl_status rollback-original "$remote/write-rollback.json" "$snaps/byId/_rollback" "${auth[@]}"         -H 'Content-Type: application/json' --data-binary "@$remote/$2")" = 200
elif test "$#" = 2; then
    request=$2
    test -f "$remote/$request"
    test "$(curl_status "put-$phase" "$remote/write-$phase.json" "$route/_update" "${auth[@]}" -X PUT -H 'Content-Type: application/json' --data-binary "@$remote/$request")" = 200
fi
test "$(curl_status "get-$phase" "$remote/read-$phase.json" "$route" "${auth[@]}")" = 200
