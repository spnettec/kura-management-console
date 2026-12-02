set -euo pipefail
cd /srv/yofc-r158
original=$(cat original-request)
[[ "$original" =~ ^[a-f0-9-]{36}$ ]]
slot="/opt/eclipse/kura/data/management-enrollment/$original"
case "$1" in
before)
    umask 077
    test ! -e identity.sha256
    sha256sum "$slot"/{complete,gateway.id,private.pk8,public.der,request.pem} > identity.sha256;;
after) sha256sum --status --strict -c identity.sha256;;
*) exit 1;;
esac
test "$(cat "$slot/gateway.id")" = yofc-r158-gw
openssl req -verify -noout -in "$slot/request.pem"
printf 'Original request %s, gateway yofc-r158-gw, public CSR SHA-256 ' "$original"
sha256sum "$slot/request.pem" | cut -d' ' -f1
