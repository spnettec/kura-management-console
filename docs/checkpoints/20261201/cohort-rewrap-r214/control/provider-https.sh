#!/usr/bin/env bash
set -euo pipefail
umask 077

remote=/srv/yofc-r214
main=kura.service
base=https://127.0.0.1
phase="${1:?phase required}"
test "$(stat -c '%d:%i' /)" = "$(cat "$remote/root")"
test "$(sha256sum /etc/machine-id | cut -d ' ' -f 1)" = "$(cut -d' ' -f1 "$remote/machine.sha256")"
case "$phase" in before|mid|after|snap|final) ;; *) exit 2 ;; esac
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
if test "$phase" = snap; then
    status=$(curl_status snapshot-create "$remote/new-encrypted-snapshot.json" /services/configuration/v2/snapshots/_write         "${auth[@]}" -X POST)
    test "$status" = 200
    python3 - "$remote" <<'PYNEW'
import hashlib,json,sys
from pathlib import Path
w=Path(sys.argv[1])
source=json.loads((w/'new-encrypted-snapshot.json').read_text())
n=source['snapshotId']
current=json.loads((w/'publish-result.json').read_text())['activeKeySha256']
path=Path('/opt/eclipse/kura/user/snapshots')/f'snapshot_{n}.xml'
body=path.read_bytes()
assert body.startswith(('KURA2.'+current+'.').encode())
with (w/'snapshot-gen2.json').open('x') as f:
    json.dump({'id':n,'path':str(path),'sha256':hashlib.sha256(body).hexdigest(),'generationKeySha256':current},f)
print((w/'snapshot-gen2.json').read_text())
PYNEW
    exit 0
fi
for label in a b; do
provider="test.kura.ProviderKeys.r214-$label"
p12="/opt/eclipse/kura/data/provider-r214-$label.p12"
store=/opt/eclipse/kura/data/store.save
ks=/services/keystores/v2/entries
post() {
    curl_status "$1" "$remote/$1.json" "$2" "${auth[@]}" -H 'Content-Type: application/json' --data-binary "@$remote/$3"
}

if test "$phase" = before; then
    test ! -e "$p12"
    test ! -e "$remote/provider-create-$label.json"
    python3 - "$provider" "$p12" > "$remote/provider-factory-input" <<'PY'
import json, sys
print(json.dumps({"configs":[{"factoryPid":"org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl","pid":sys.argv[1],"properties":{"keystore.path":{"type":"STRING","value":sys.argv[2]},"randomize.password":{"type":"BOOLEAN","value":True}}}],"takeSnapshot":True}))
PY
    status="$(post "provider-create-$label" /services/configuration/v2/factoryComponents provider-factory-input)"
    test "$status" = 200 || test "$status" = 204
    for attempt in $(seq 1 30); do
        if test -s "$p12" && test -s "$store"; then
            break
        fi
        sleep 2
    done
    test -s "$p12" && test -s "$store"
    python3 - "$provider" > "$remote/provider-keypair-input" <<'PY'
import json,sys
print(json.dumps({"keystoreServicePid":sys.argv[1],"alias":"r214-test-signing-key","algorithm":"RSA","size":2048,"signatureAlgorithm":"SHA256WithRSA","attributes":"CN=yofc-r214-provider-generated"}))
PY
    test "$(post "provider-keypair-$label" "$ks/keypair" provider-keypair-input)" = 204
fi

python3 - "$provider" "$phase" > "$remote/provider-csr-input-$phase" <<'PY'
import json, sys
print(json.dumps({"keystoreServicePid":sys.argv[1],"alias":"r214-test-signing-key","signatureAlgorithm":"SHA256WithRSA","attributes":"CN=yofc-r214-provider-"+sys.argv[2]}))
PY
status="$(post "provider-csr-$phase-$label" "$ks/csr" "provider-csr-input-$phase")"
test "$status" = 200
python3 - "$remote/provider-csr-$phase-$label.json" > "$remote/provider-$phase-$label.csr" <<'PY'
import json,sys
print(json.load(open(sys.argv[1]))["signingRequest"].strip())
PY
openssl req -in "$remote/provider-$phase-$label.csr" -noout -verify -subject
openssl req -in "$remote/provider-$phase-$label.csr" -pubkey -noout | openssl pkey -pubin -outform DER | sha256sum | cut -d ' ' -f 1 > "$remote/spki-$phase-$label"
cat "$remote/spki-$phase-$label"
sha256sum "$p12" "$store" | tee "$remote/provider-material-$phase-$label.sha256"
stat -c '%d:%i %U:%G %a %s %n' "$p12" "$store"
if test "$phase" != before; then
    cmp "$remote/spki-before-$label" "$remote/spki-$phase-$label"
    test "$(sed -n '1p' "$remote/provider-material-before-$label.sha256")" = "$(sed -n '1p' "$remote/provider-material-$phase-$label.sha256")"
fi

done
! cmp -s "$remote/spki-$phase-a" "$remote/spki-$phase-b"
